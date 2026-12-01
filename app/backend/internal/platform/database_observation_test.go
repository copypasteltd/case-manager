package platform

import (
	"context"
	"encoding/json"
	"errors"
	"strings"
	"sync"
	"testing"
	"time"

	"github.com/jackc/pgx/v5"
	"github.com/jackc/pgx/v5/pgxpool"
)

func TestDatabaseObservationDefaultsOffAndBoundedSampling(t *testing.T) {
	c, err := databaseObservations(settingsEnvironment(nil))
	if err != nil || c.enabled || c.every != 100 {
		t.Fatal("observation must default off", c, err)
	}
	for _, raw := range []string{"0", "10001", "18446744073709551616", "synthetic-secret"} {
		_, err := databaseObservations(settingsEnvironment(map[string]string{"CP_OBSERVABILITY_SAMPLE_EVERY": raw}))
		if err == nil || strings.Contains(err.Error(), "synthetic-secret") {
			t.Fatal("sampling bound or redaction failed")
		}
	}
	if _, err = databaseObservations(settingsEnvironment(map[string]string{"CP_OBSERVABILITY_ENABLED": "yes"})); err == nil {
		t.Fatal("ambiguous opt-in admitted")
	}
	if ReadDatabaseObservation(nil).Enabled {
		t.Fatal("missing pool claimed coverage")
	}
}

func TestDatabaseTracerDropsSQLArgsAndCountsSamplingDenominators(t *testing.T) {
	tracer := newDatabaseTracer(2)
	ctx, request := ObserveRequestDatabase(context.Background())
	for i := 0; i < 5; i++ {
		query := tracer.TraceQueryStart(ctx, nil, pgx.TraceQueryStartData{SQL: "synthetic-secret-query", Args: []any{"synthetic-secret-arg"}})
		tracer.TraceQueryEnd(query, nil, pgx.TraceQueryEndData{Err: context.DeadlineExceeded})
	}
	acquire := tracer.TraceAcquireStart(ctx, nil, pgxpool.TraceAcquireStartData{})
	tracer.TraceAcquireEnd(acquire, nil, pgxpool.TraceAcquireEndData{Err: context.Canceled})
	metrics := request.Snapshot()
	if metrics[databaseSQL].Observed != 5 || metrics[databaseSQL].Samples != 3 || metrics[databaseSQL].ErrorSamples != 3 || metrics[databaseSQL].DeadlineSamples != 3 || metrics[databaseAcquire].CanceledSamples != 1 {
		t.Fatal("sample counts or error denominators incorrect", metrics)
	}
	body, err := json.Marshal(metrics)
	if err != nil || strings.Contains(string(body), "synthetic-secret") || strings.Contains(string(body), "query") || strings.Contains(string(body), "Args") {
		t.Fatal("raw driver data survived redacted aggregation")
	}
}

func TestDatabaseDurationHistogramClipsOnlyTotalsAndKeepsOverflow(t *testing.T) {
	var metric DatabaseDurationMetric
	for _, d := range []time.Duration{-time.Second, time.Millisecond, time.Millisecond + time.Nanosecond, 60 * time.Second, 61 * time.Second} {
		recordDatabaseDuration(&metric, d, nil, false, false)
	}
	if metric.Samples != 5 || metric.Buckets[0] != 2 || metric.Buckets[1] != 1 || metric.Buckets[11] != 1 || metric.Buckets[12] != 1 || metric.MaxMilliseconds != 60000 || metric.TotalMilliseconds != 120002 {
		t.Fatal("histogram boundaries or clipping changed", metric)
	}
}

func TestDatabaseTransactionBoundariesAreTopLevelAndClientSide(t *testing.T) {
	tracer := newDatabaseTracer(2)
	ctx, request := ObserveRequestDatabase(context.Background())
	conn := &pgx.Conn{}
	started := time.Now().Add(-time.Second)
	tracer.transactionBoundary(ctx, conn, 'T', false, started, nil, false)
	tracer.transactionBoundary(ctx, conn, 'T', false, started, nil, false) // savepoint is not a new transaction
	tracer.transactionBoundary(ctx, conn, 'E', false, started, errors.New("synthetic-secret"), false)
	tracer.transactionBoundary(ctx, conn, 'I', false, started, nil, true)
	// The second transaction is not sampled, but must still occupy one map slot
	// until it ends, rather than treating each statement as a new transaction.
	tracer.transactionBoundary(ctx, conn, 'T', false, started, nil, false)
	tracer.transactionBoundary(ctx, conn, 'T', false, started, nil, false)
	tracer.transactionBoundary(ctx, conn, 'I', false, started, nil, false)
	tracer.transactionBoundary(ctx, conn, 'T', false, started, nil, false)
	tracer.TraceRelease(nil, pgxpool.TraceReleaseData{Conn: conn})
	m := request.Snapshot()[databaseTransaction]
	if m.Observed != 3 || m.Samples != 2 || m.RollbackSamples != 1 || m.IncompleteSamples != 1 || m.ErrorSamples != 0 || len(tracer.transactions) != 0 {
		t.Fatal("transaction rollback/abandonment or bounded sample semantics changed", m)
	}
}

func TestDatabaseTracerFixedMemoryConcurrentCounters(t *testing.T) {
	tracer := newDatabaseTracer(1)
	ctx, request := ObserveRequestDatabase(context.Background())
	var group sync.WaitGroup
	for i := 0; i < 12; i++ {
		group.Add(1)
		go func() {
			defer group.Done()
			for j := 0; j < 20; j++ {
				query := tracer.TraceQueryStart(ctx, nil, pgx.TraceQueryStartData{})
				tracer.TraceQueryEnd(query, nil, pgx.TraceQueryEndData{})
				_ = request.Snapshot()
			}
		}()
	}
	group.Wait()
	m := request.Snapshot()[databaseSQL]
	if m.Observed != 240 || m.Samples != 240 {
		t.Fatal("concurrent fixed counters lost observations", m)
	}
}
