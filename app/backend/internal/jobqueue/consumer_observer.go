package jobqueue

import (
	"context"
	"errors"
	"log/slog"
	"sync"
	"time"
)

// ConsumerLagReader reads only the caller-supplied actual consumer descriptor.
type ConsumerLagReader func(context.Context, ConsumerLagOptions) (ConsumerLagSnapshot, error)

// ConsumerObserver is default-off, synchronous, and owns no worker or listener.
// A source snapshot is not a delivery heartbeat or an end-to-end SLO.
type ConsumerObserver struct {
	options  ConsumerLagOptions
	reader   ConsumerLagReader
	logger   *slog.Logger
	now      func() time.Time
	mu       sync.Mutex
	next     time.Time
	inflight bool
}

// NewConsumerObserver retains an exact descriptor copy. DegradedAfter is an
// explicit caller operational threshold, never an inferred delivery promise.
func NewConsumerObserver(options ConsumerLagOptions, reader ConsumerLagReader, logger *slog.Logger) (*ConsumerObserver, error) {
	if err := validateConsumerLag(options); err != nil {
		return nil, err
	}
	if options.Enabled && (reader == nil || logger == nil) {
		return nil, errors.New("enabled consumer observation requires a reader and logger")
	}
	options.Consumer.EventTypes = append([]string(nil), options.Consumer.EventTypes...)
	return &ConsumerObserver{options: options, reader: reader, logger: logger, now: time.Now}, nil
}

// Sample returns whether a read was attempted, NOT whether it was accepted or
// healthy. Due time advances before success/error; calls never overlap, even
// across a backward clock jump. The mutex is not held during database/log I/O.
func (o *ConsumerObserver) Sample(ctx context.Context) bool {
	if o == nil || !o.options.Enabled || ctx == nil || ctx.Err() != nil {
		return false
	}
	o.mu.Lock()
	now := o.now()
	if o.inflight || now.Before(o.next) || ctx.Err() != nil {
		o.mu.Unlock()
		return false
	}
	o.inflight, o.next = true, now.Add(time.Minute)
	o.mu.Unlock()
	defer func() {
		o.mu.Lock()
		o.inflight = false
		o.mu.Unlock()
	}()

	child, cancel := context.WithTimeout(ctx, time.Second)
	defer cancel()
	if ctx.Err() != nil {
		return false
	}
	options := o.options
	options.Consumer.EventTypes = append([]string(nil), options.Consumer.EventTypes...)
	snapshot, err := o.reader(child, options)
	if err == nil {
		err = child.Err()
	}
	status, state, sampleError := "observed", snapshot.State, "none"
	if err != nil || !validConsumerObservation(snapshot, options.Consumer.Name) {
		status, state, sampleError = "error", "unknown", "read_failed"
		if errors.Is(err, context.Canceled) {
			sampleError = "cancelled"
		} else if errors.Is(err, context.DeadlineExceeded) {
			sampleError = "deadline"
		}
	}
	attrs := []slog.Attr{
		slog.Int("log_schema", 179),
		slog.String("consumer", o.options.Consumer.Name),
		slog.String("sample_status", status),
		slog.String("source_state", state),
		slog.String("sample_error", sampleError),
	}
	if status == "observed" {
		attrs = append(attrs,
			slog.Any("observed_at", snapshot.ObservedAt),
			slog.Any("last_processed_at", snapshot.LastProcessedAt),
			slog.Any("last_job_succeeded_at", snapshot.LastJobSucceededAt),
			slog.Int64("pending", snapshot.Pending),
			slog.Int64("processed", snapshot.Processed),
			slog.Int64("queued", snapshot.Queued),
			slog.Int64("running", snapshot.Running),
			slog.Int64("retry_wait", snapshot.RetryWait),
			slog.Int64("dead", snapshot.Dead),
			slog.Int64("succeeded", snapshot.Succeeded),
			slog.Int64("cancelled", snapshot.Cancelled),
			slog.Int64("expired_leases", snapshot.ExpiredLeases),
			slog.Int64("missing_job_references", snapshot.MissingJobReferences),
			slog.Int64("oldest_pending_age_ms", snapshot.OldestPendingAge.Milliseconds()),
			slog.Int64("claim_delay_ms", snapshot.ClaimDelay.Milliseconds()))
	}
	o.logger.LogAttrs(ctx, slog.LevelInfo, "consumer_observation", attrs...)
	return true
}

func validConsumerObservation(s ConsumerLagSnapshot, consumer string) bool {
	if s.Consumer != consumer || (s.State != "unknown" && s.State != "observed" && s.State != "degraded") {
		return false
	}
	for _, count := range []int64{s.Pending, s.Processed, s.Queued, s.Running, s.RetryWait, s.Dead, s.Succeeded, s.Cancelled, s.ExpiredLeases, s.MissingJobReferences} {
		if count < 0 {
			return false
		}
	}
	return s.OldestPendingAge >= 0 && s.ClaimDelay >= 0
}
