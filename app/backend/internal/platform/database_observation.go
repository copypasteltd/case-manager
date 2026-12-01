package platform

import (
	"context"
	"errors"
	"os"
	"strconv"
	"sync"
	"time"

	"github.com/jackc/pgx/v5"
	"github.com/jackc/pgx/v5/pgxpool"
)

const (
	databaseAcquire = iota
	databaseSQL
	databaseTransaction
	databaseCopy
	databaseBatch
	databaseOperationCount
)

var databaseOperations = [databaseOperationCount]string{"pool_acquire", "sql_client", "transaction_client", "copy_client", "batch_client"}
var databaseBucketMilliseconds = [...]int64{1, 5, 10, 25, 50, 100, 250, 500, 1000, 5000, 15000, 60000}

// DatabaseDurationMetric contains only bounded counters and a fixed histogram.
// Buckets are non-cumulative; the final bucket is >60s. Observed is the sampling
// denominator, Samples the histogram denominator. Durations are clipped at 60s
// in totals/max, not represented as invented quantiles on low sample volumes.
type DatabaseDurationMetric struct {
	Operation         string
	Observed          uint64
	Samples           uint64
	ErrorSamples      uint64
	CanceledSamples   uint64
	DeadlineSamples   uint64
	IncompleteSamples uint64
	RollbackSamples   uint64
	TotalMilliseconds int64
	MaxMilliseconds   int64
	Buckets           [13]uint64
}

type DatabaseObservationSnapshot struct {
	Enabled                 bool
	SampleEvery             uint64
	StartedAt               time.Time
	CapturedAt              time.Time
	BucketUpperMilliseconds [12]int64
	Metrics                 [databaseOperationCount]DatabaseDurationMetric
}

type databaseObservationConfig struct {
	enabled bool
	every   uint64
}

func databaseObservations(getenv func(string) string) (databaseObservationConfig, error) {
	c := databaseObservationConfig{every: 100}
	switch getenv("CP_OBSERVABILITY_ENABLED") {
	case "", "false":
	case "true":
		c.enabled = true
	default:
		return c, errors.New("CP_OBSERVABILITY_ENABLED must be true or false")
	}
	if raw := getenv("CP_OBSERVABILITY_SAMPLE_EVERY"); raw != "" {
		n, err := strconv.ParseUint(raw, 10, 64)
		if err != nil || n < 1 || n > 10000 {
			return c, errors.New("CP_OBSERVABILITY_SAMPLE_EVERY must be between 1 and 10000")
		}
		c.every = n
	}
	return c, nil
}

// RequestDatabaseObservation is an ephemeral, fixed-size per-request aggregate.
// It retains neither request identifiers nor SQL, parameters, errors or bodies.
// It does not retain arbitrary route/tenant/resource labels.
type RequestDatabaseObservation struct {
	mu      sync.Mutex
	metrics [databaseOperationCount]DatabaseDurationMetric
}
type requestDatabaseObservationKey struct{}

func ObserveRequestDatabase(ctx context.Context) (context.Context, *RequestDatabaseObservation) {
	r := &RequestDatabaseObservation{}
	return context.WithValue(ctx, requestDatabaseObservationKey{}, r), r
}

func (r *RequestDatabaseObservation) Snapshot() [databaseOperationCount]DatabaseDurationMetric {
	r.mu.Lock()
	defer r.mu.Unlock()
	metrics := r.metrics
	for i := range metrics {
		metrics[i].Operation = databaseOperations[i]
	}
	return metrics
}

type databaseTraceStamp struct {
	started time.Time
	sampled bool
	request *RequestDatabaseObservation
}
type databaseQueryTraceKey struct{}
type databaseAcquireTraceKey struct{}
type databaseCopyTraceKey struct{}
type databaseBatchTraceKey struct{}

type databaseTracer struct {
	mu      sync.Mutex
	every   uint64
	started time.Time
	metrics [databaseOperationCount]DatabaseDurationMetric
	// At most one sampled top-level transaction per pool connection (max64).
	transactions map[*pgx.Conn]databaseTraceStamp
}

var _ pgx.QueryTracer = (*databaseTracer)(nil)
var _ pgx.CopyFromTracer = (*databaseTracer)(nil)
var _ pgx.BatchTracer = (*databaseTracer)(nil)
var _ pgxpool.AcquireTracer = (*databaseTracer)(nil)
var _ pgxpool.ReleaseTracer = (*databaseTracer)(nil)

func newDatabaseTracer(every uint64) *databaseTracer {
	return &databaseTracer{every: every, started: time.Now().UTC(), transactions: make(map[*pgx.Conn]databaseTraceStamp)}
}

func (t *databaseTracer) start(ctx context.Context, operation int) databaseTraceStamp {
	t.mu.Lock()
	m := &t.metrics[operation]
	m.Observed++
	sampled := (m.Observed-1)%t.every == 0
	t.mu.Unlock()
	r, _ := ctx.Value(requestDatabaseObservationKey{}).(*RequestDatabaseObservation)
	if r != nil {
		r.mu.Lock()
		r.metrics[operation].Observed++
		r.mu.Unlock()
	}
	return databaseTraceStamp{started: time.Now(), sampled: sampled, request: r}
}

func recordDatabaseDuration(m *DatabaseDurationMetric, elapsed time.Duration, err error, incomplete, rollback bool) {
	if elapsed < 0 {
		elapsed = 0
	}
	milliseconds := elapsed.Milliseconds()
	bucket := len(databaseBucketMilliseconds)
	for i, upper := range databaseBucketMilliseconds {
		if elapsed <= time.Duration(upper)*time.Millisecond {
			bucket = i
			break
		}
	}
	m.Buckets[bucket]++
	if milliseconds > 60000 {
		milliseconds = 60000
	}
	m.Samples++
	m.TotalMilliseconds += milliseconds
	if milliseconds > m.MaxMilliseconds {
		m.MaxMilliseconds = milliseconds
	}
	if err != nil {
		m.ErrorSamples++
	}
	if errors.Is(err, context.Canceled) {
		m.CanceledSamples++
	}
	if errors.Is(err, context.DeadlineExceeded) {
		m.DeadlineSamples++
	}
	if incomplete {
		m.IncompleteSamples++
	}
	if rollback {
		m.RollbackSamples++
	}
}

func (t *databaseTracer) end(operation int, stamp databaseTraceStamp, err error, incomplete, rollback bool) {
	if !stamp.sampled || stamp.started.IsZero() {
		return
	}
	elapsed := time.Since(stamp.started)
	t.mu.Lock()
	recordDatabaseDuration(&t.metrics[operation], elapsed, err, incomplete, rollback)
	t.mu.Unlock()
	if stamp.request != nil {
		stamp.request.mu.Lock()
		recordDatabaseDuration(&stamp.request.metrics[operation], elapsed, err, incomplete, rollback)
		stamp.request.mu.Unlock()
	}
}

func (t *databaseTracer) TraceAcquireStart(ctx context.Context, _ *pgxpool.Pool, _ pgxpool.TraceAcquireStartData) context.Context {
	stamp := t.start(ctx, databaseAcquire)
	if !stamp.sampled {
		return ctx
	}
	return context.WithValue(ctx, databaseAcquireTraceKey{}, stamp)
}
func (t *databaseTracer) TraceAcquireEnd(ctx context.Context, _ *pgxpool.Pool, data pgxpool.TraceAcquireEndData) {
	stamp, _ := ctx.Value(databaseAcquireTraceKey{}).(databaseTraceStamp)
	t.end(databaseAcquire, stamp, data.Err, false, false)
}

func (t *databaseTracer) TraceQueryStart(ctx context.Context, _ *pgx.Conn, _ pgx.TraceQueryStartData) context.Context {
	// Intentionally never inspect or retain TraceQueryStartData.SQL or Args.
	return context.WithValue(ctx, databaseQueryTraceKey{}, t.start(ctx, databaseSQL))
}
func (t *databaseTracer) TraceQueryEnd(ctx context.Context, conn *pgx.Conn, data pgx.TraceQueryEndData) {
	stamp, _ := ctx.Value(databaseQueryTraceKey{}).(databaseTraceStamp)
	t.end(databaseSQL, stamp, data.Err, false, false)
	if conn != nil {
		t.transactionBoundary(ctx, conn, conn.PgConn().TxStatus(), conn.IsClosed(), stamp.started, data.Err, data.CommandTag.String() == "ROLLBACK")
	}
}

// pgx has no transaction tracer. Boundaries are derived from server TxStatus
// after client operations, not parsed SQL. Nested savepoints are not separate
// transactions, and BEGIN+COMMIT inside one batch is not observable here.
// These durations include client work/network/row consumption and possible
// server waits. They do NOT decompose pure server SQL time or lock waits.
func (t *databaseTracer) transactionBoundary(ctx context.Context, conn *pgx.Conn, status byte, closed bool, started time.Time, err error, rollback bool) {
	t.mu.Lock()
	prior, tracked := t.transactions[conn]
	finished := tracked && (closed || status == 'I')
	if finished {
		delete(t.transactions, conn)
	}
	begin := !tracked && !closed && (status == 'T' || status == 'E') && !started.IsZero()
	if begin {
		m := &t.metrics[databaseTransaction]
		m.Observed++
		if len(t.transactions) < 64 {
			r, _ := ctx.Value(requestDatabaseObservationKey{}).(*RequestDatabaseObservation)
			if r != nil {
				r.mu.Lock()
				r.metrics[databaseTransaction].Observed++
				r.mu.Unlock()
			}
			t.transactions[conn] = databaseTraceStamp{started: started, sampled: (m.Observed-1)%t.every == 0, request: r}
		}
	}
	t.mu.Unlock()
	if finished {
		t.end(databaseTransaction, prior, err, closed, rollback)
	}
}

func (t *databaseTracer) TraceRelease(_ *pgxpool.Pool, data pgxpool.TraceReleaseData) {
	t.mu.Lock()
	stamp, tracked := t.transactions[data.Conn]
	delete(t.transactions, data.Conn)
	t.mu.Unlock()
	if tracked {
		// A discarded, uncompleted transaction is not reported as success.
		t.end(databaseTransaction, stamp, nil, true, false)
	}
}

func (t *databaseTracer) TraceCopyFromStart(ctx context.Context, _ *pgx.Conn, _ pgx.TraceCopyFromStartData) context.Context {
	return context.WithValue(ctx, databaseCopyTraceKey{}, t.start(ctx, databaseCopy))
}
func (t *databaseTracer) TraceCopyFromEnd(ctx context.Context, _ *pgx.Conn, data pgx.TraceCopyFromEndData) {
	stamp, _ := ctx.Value(databaseCopyTraceKey{}).(databaseTraceStamp)
	t.end(databaseCopy, stamp, data.Err, false, false)
}
func (t *databaseTracer) TraceBatchStart(ctx context.Context, _ *pgx.Conn, _ pgx.TraceBatchStartData) context.Context {
	return context.WithValue(ctx, databaseBatchTraceKey{}, t.start(ctx, databaseBatch))
}
func (t *databaseTracer) TraceBatchQuery(context.Context, *pgx.Conn, pgx.TraceBatchQueryData) {}
func (t *databaseTracer) TraceBatchEnd(ctx context.Context, conn *pgx.Conn, data pgx.TraceBatchEndData) {
	stamp, _ := ctx.Value(databaseBatchTraceKey{}).(databaseTraceStamp)
	t.end(databaseBatch, stamp, data.Err, false, false)
	if conn != nil {
		t.transactionBoundary(ctx, conn, conn.PgConn().TxStatus(), conn.IsClosed(), stamp.started, data.Err, false)
	}
}

// ReadDatabaseObservation exposes a local, read-only snapshot to trusted callers.
// It starts no listener, exporter, goroutine or timer, and does not log secrets.
// A disabled snapshot means unknown coverage, not a zero-latency database.
func ReadDatabaseObservation(pool *pgxpool.Pool) DatabaseObservationSnapshot {
	r := DatabaseObservationSnapshot{CapturedAt: time.Now().UTC(), BucketUpperMilliseconds: databaseBucketMilliseconds}
	if pool == nil {
		return r
	}
	t, ok := pool.Config().ConnConfig.Tracer.(*databaseTracer)
	if !ok {
		return r
	}
	t.mu.Lock()
	r.Enabled, r.SampleEvery, r.StartedAt, r.Metrics = true, t.every, t.started, t.metrics
	t.mu.Unlock()
	for i := range r.Metrics {
		r.Metrics[i].Operation = databaseOperations[i]
	}
	return r
}

func configuredDatabaseTracer() (*databaseTracer, error) {
	config, err := databaseObservations(os.Getenv)
	if err != nil || !config.enabled {
		return nil, err
	}
	return newDatabaseTracer(config.every), nil
}
