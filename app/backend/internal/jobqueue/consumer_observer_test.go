package jobqueue

import (
	"bytes"
	"context"
	"encoding/json"
	"errors"
	"io"
	"log/slog"
	"reflect"
	"strings"
	"testing"
	"time"
)

func consumerObserverOptions() ConsumerLagOptions {
	o := lagOptions()
	o.Consumer.Name, o.DegradedAfter = "fixture.observer", 5*time.Minute
	return o
}

func consumerObserverFixture(t *testing.T, reader ConsumerLagReader) (*ConsumerObserver, *bytes.Buffer) {
	t.Helper()
	var b bytes.Buffer
	o, err := NewConsumerObserver(consumerObserverOptions(), reader, slog.New(slog.NewJSONHandler(&b, nil)))
	if err != nil {
		t.Fatal(err)
	}
	return o, &b
}

// Enforce the complete JSON boundary, including null timestamps and no extra record.
func consumerObservationRecord(t *testing.T, b *bytes.Buffer, observed bool) map[string]any {
	t.Helper()
	decoder := json.NewDecoder(bytes.NewReader(b.Bytes()))
	var record map[string]any
	if err := decoder.Decode(&record); err != nil {
		t.Fatal("invalid observation JSON", err)
	}
	keys := "time level msg log_schema consumer sample_status source_state sample_error"
	if observed {
		keys += " observed_at last_processed_at last_job_succeeded_at pending processed queued running retry_wait dead succeeded cancelled expired_leases missing_job_references oldest_pending_age_ms claim_delay_ms"
	}
	allowed := strings.Fields(keys)
	if len(record) != len(allowed) {
		t.Fatal("observation fields escaped allowlist")
	}
	for _, key := range allowed {
		if _, ok := record[key]; !ok {
			t.Fatal("missing allowed field", key)
		}
	}
	if decoder.Decode(new(any)) != io.EOF {
		t.Fatal("unexpected extra observation record")
	}
	if record["msg"] != "consumer_observation" || record["log_schema"] != float64(179) || record["consumer"] != "fixture.observer" {
		t.Fatal("fixed observation identity changed")
	}
	return record
}

func TestConsumerObserverDefaultOffCancelledAndValidation(t *testing.T) {
	calls := 0
	reader := func(context.Context, ConsumerLagOptions) (ConsumerLagSnapshot, error) {
		calls++
		return ConsumerLagSnapshot{}, nil
	}
	o, b := consumerObserverFixture(t, reader)
	options := consumerObserverOptions()
	options.Enabled = false
	disabled, err := NewConsumerObserver(options, nil, nil)
	if err != nil || disabled.Sample(context.Background()) || (*ConsumerObserver)(nil).Sample(context.Background()) {
		t.Fatal("default off must be inert")
	}
	o.options.Enabled = false
	if o.Sample(context.Background()) {
		t.Fatal("disabled sample attempted")
	}
	o.options.Enabled = true
	ctx, cancel := context.WithCancel(context.Background())
	cancel()
	if o.Sample(ctx) || calls != 0 || b.Len() != 0 {
		t.Fatal("cancelled/default-off query or log")
	}
	for _, deps := range []struct {
		reader ConsumerLagReader
		logger *slog.Logger
	}{{nil, o.logger}, {reader, nil}, {nil, nil}} {
		if _, err := NewConsumerObserver(consumerObserverOptions(), deps.reader, deps.logger); err == nil {
			t.Fatal("enabled nil dependencies accepted")
		}
	}
	for _, change := range []func(*ConsumerLagOptions){
		func(o *ConsumerLagOptions) { o.Consumer.Name = "private/invalid" },
		func(o *ConsumerLagOptions) { o.Consumer.EventTypes = []string{"fixture.event", "fixture.event"} },
		func(o *ConsumerLagOptions) { o.Consumer.SchemaVersion = 0 },
		func(o *ConsumerLagOptions) { o.DegradedAfter = 0 },
	} {
		bad := consumerObserverOptions()
		change(&bad)
		if _, err := NewConsumerObserver(bad, reader, o.logger); err == nil {
			t.Fatal("consumer validation bypassed")
		}
	}
}

func TestConsumerObserverMinuteErrorsBackwardClockAndDescriptorClone(t *testing.T) {
	options := consumerObserverOptions()
	original := append([]string(nil), options.Consumer.EventTypes...)
	calls := 0
	now := time.Unix(1000, 0)
	var b bytes.Buffer
	o, err := NewConsumerObserver(options, func(ctx context.Context, got ConsumerLagOptions) (ConsumerLagSnapshot, error) {
		calls++
		if !got.Enabled || got.Consumer.Name != options.Consumer.Name || got.Consumer.SchemaVersion != options.Consumer.SchemaVersion || got.DegradedAfter != 5*time.Minute || !reflect.DeepEqual(got.Consumer.EventTypes, original) || reflect.ValueOf(got.Consumer.Build).Pointer() != reflect.ValueOf(options.Consumer.Build).Pointer() {
			t.Fatal("actual descriptor changed")
		}
		got.Consumer.EventTypes[0] = "reader.mutation"
		return ConsumerLagSnapshot{Consumer: "private.secret", Pending: 999}, errors.New("private SQL payload org user job event")
	}, slog.New(slog.NewJSONHandler(&b, nil)))
	if err != nil {
		t.Fatal(err)
	}
	o.now = func() time.Time { return now }
	options.Consumer.EventTypes[0] = "caller.mutation"
	if !o.Sample(context.Background()) || o.Sample(context.Background()) {
		t.Fatal("attempt/error cadence changed")
	}
	now = now.Add(-time.Hour)
	if o.Sample(context.Background()) {
		t.Fatal("backward clock permitted early sample")
	}
	now = time.Unix(1060, 0)
	b.Reset()
	if !o.Sample(context.Background()) || calls != 2 {
		t.Fatal("failed attempt did not advance due time")
	}
	r := consumerObservationRecord(t, &b, false)
	if r["source_state"] != "unknown" || r["sample_error"] != "read_failed" || strings.Contains(b.String(), "private") {
		t.Fatal("error leaked partial state or raw error")
	}
}

func TestConsumerObserverInflightReentrantAndDeadline(t *testing.T) {
	entered, release, done := make(chan struct{}), make(chan struct{}), make(chan bool, 1)
	o, _ := consumerObserverFixture(t, func(context.Context, ConsumerLagOptions) (ConsumerLagSnapshot, error) {
		close(entered)
		<-release
		return ConsumerLagSnapshot{Consumer: "fixture.observer", State: "unknown"}, nil
	})
	go func() { done <- o.Sample(context.Background()) }()
	select {
	case <-entered:
	case <-time.After(2 * time.Second):
		t.Fatal("sample did not enter reader")
	}
	if !o.mu.TryLock() {
		close(release)
		<-done
		t.Fatal("mutex held during read")
	}
	o.next = time.Time{} // Even a newly due call cannot overlap a read.
	o.mu.Unlock()
	for i := 0; i < 100; i++ {
		if o.Sample(context.Background()) {
			t.Error("overlapping reader")
		}
	}
	close(release)
	if !<-done {
		t.Fatal("first sample was not attempted")
	}
	for _, short := range []bool{false, true} {
		parent := context.Background()
		var parentDeadline time.Time
		cancel := func() {}
		if short {
			parent, cancel = context.WithTimeout(parent, 50*time.Millisecond)
			parentDeadline, _ = parent.Deadline()
		}
		start := time.Now()
		bounded, _ := consumerObserverFixture(t, func(ctx context.Context, _ ConsumerLagOptions) (ConsumerLagSnapshot, error) {
			deadline, ok := ctx.Deadline()
			if !ok || deadline.After(start.Add(time.Second)) && deadline.Sub(start) > time.Second+20*time.Millisecond || short && deadline.After(parentDeadline) {
				t.Error("unbounded/widened parent deadline")
			}
			return ConsumerLagSnapshot{}, context.DeadlineExceeded
		})
		if !bounded.Sample(parent) {
			t.Error("bounded call not attempted")
		}
		cancel()
	}
}

func TestConsumerObserverStateErrorsAndJSONPrivacy(t *testing.T) {
	for _, state := range []string{"unknown", "observed", "degraded"} {
		o, b := consumerObserverFixture(t, func(context.Context, ConsumerLagOptions) (ConsumerLagSnapshot, error) {
			return ConsumerLagSnapshot{Consumer: "fixture.observer", State: state}, nil
		})
		if !o.Sample(context.Background()) {
			t.Fatal("snapshot not attempted")
		}
		r := consumerObservationRecord(t, b, true)
		if r["source_state"] != state || r["sample_status"] != "observed" || r["sample_error"] != "none" || r["observed_at"] != nil || r["last_processed_at"] != nil || r["last_job_succeeded_at"] != nil {
			t.Fatal("nullable/history state changed")
		}
	}
	for _, tc := range []struct {
		err            error
		classification string
	}{{context.Canceled, "cancelled"}, {context.DeadlineExceeded, "deadline"}, {errors.New("SQL args body private"), "read_failed"}} {
		o, b := consumerObserverFixture(t, func(context.Context, ConsumerLagOptions) (ConsumerLagSnapshot, error) {
			now := time.Now()
			return ConsumerLagSnapshot{Consumer: "fixture.observer", State: "degraded", Pending: 999, ObservedAt: &now}, tc.err
		})
		if !o.Sample(context.Background()) {
			t.Fatal("error is still an attempt")
		}
		r := consumerObservationRecord(t, b, false)
		if r["sample_status"] != "error" || r["source_state"] != "unknown" || r["sample_error"] != tc.classification || strings.Contains(b.String(), "private") {
			t.Fatal("unsafe error log")
		}
	}
	changes := []func(*ConsumerLagSnapshot){func(s *ConsumerLagSnapshot) { s.State = "private-state" }, func(s *ConsumerLagSnapshot) { s.Consumer = "private.consumer" }, func(s *ConsumerLagSnapshot) { s.OldestPendingAge = -1 }, func(s *ConsumerLagSnapshot) { s.ClaimDelay = -1 }}
	for i := 0; i < 10; i++ {
		index := i
		changes = append(changes, func(s *ConsumerLagSnapshot) {
			counts := []*int64{&s.Pending, &s.Processed, &s.Queued, &s.Running, &s.RetryWait, &s.Dead, &s.Succeeded, &s.Cancelled, &s.ExpiredLeases, &s.MissingJobReferences}
			*counts[index] = -1
		})
	}
	for _, change := range changes {
		o, b := consumerObserverFixture(t, func(context.Context, ConsumerLagOptions) (ConsumerLagSnapshot, error) {
			s := ConsumerLagSnapshot{Consumer: "fixture.observer", State: "observed"}
			change(&s)
			return s, nil
		})
		o.Sample(context.Background())
		r := consumerObservationRecord(t, b, false)
		if r["sample_status"] != "error" || r["sample_error"] != "read_failed" || strings.Contains(b.String(), "private") {
			t.Fatal("invalid snapshot leaked")
		}
	}
}
