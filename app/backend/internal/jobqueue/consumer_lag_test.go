package jobqueue

import (
	"context"
	"errors"
	"reflect"
	"strings"
	"testing"
	"time"

	"github.com/jackc/pgx/v5"
)

type lagFixtureRow struct {
	values map[int]any
	err    error
}

func (r lagFixtureRow) Scan(dest ...any) error {
	for i, target := range dest {
		value := reflect.ValueOf(target).Elem()
		value.Set(reflect.Zero(value.Type()))
		if v, ok := r.values[i]; ok {
			value.Set(reflect.ValueOf(v))
		}
	}
	return r.err
}

type lagFixtureQuery struct {
	row      lagFixtureRow
	calls    int
	sql      string
	args     []any
	deadline time.Time
}

func (q *lagFixtureQuery) QueryRow(ctx context.Context, sql string, args ...any) pgx.Row {
	q.calls++
	q.sql, q.args = sql, args
	q.deadline, _ = ctx.Deadline()
	return q.row
}
func lagOptions() ConsumerLagOptions {
	return ConsumerLagOptions{Enabled: true, Consumer: Consumer{Name: "fixture.consumer", EventTypes: []string{"fixture.event"}, SchemaVersion: 1,
		Build: func(Event) (Input, error) { panic("read-only lag must never call Build") }}, DegradedAfter: time.Minute}
}

func TestConsumerLagDisabledUnknownAndInputBounds(t *testing.T) {
	options := lagOptions()
	options.Enabled = false
	r, err := (Queue{}).ConsumerLag(context.Background(), options)
	if err != nil || r.State != "disabled" || r.ObservedAt != nil {
		t.Fatal("disabled consumer was queried or alarmed", r, err)
	}
	options.Enabled = true
	r, err = (Queue{}).ConsumerLag(context.Background(), options)
	if err == nil || r.State != "unknown" || r.ObservedAt != nil {
		t.Fatal("missing database reported healthy", r, err)
	}
	for _, change := range []func(*ConsumerLagOptions){
		func(o *ConsumerLagOptions) { o.Consumer.Name = "synthetic/secret" },
		func(o *ConsumerLagOptions) { o.Consumer.EventTypes = nil },
		func(o *ConsumerLagOptions) { o.Consumer.EventTypes = []string{"fixture.event", "fixture.event"} },
		func(o *ConsumerLagOptions) { o.Consumer.EventTypes = []string{"bad event"} },
		func(o *ConsumerLagOptions) { o.Consumer.SchemaVersion = 0 },
		func(o *ConsumerLagOptions) { o.DegradedAfter = 0 },
		func(o *ConsumerLagOptions) { o.DegradedAfter = 25 * time.Hour },
	} {
		o := lagOptions()
		change(&o)
		query := &lagFixtureQuery{}
		if _, err = readConsumerLag(context.Background(), query, o); err == nil || query.calls != 0 {
			t.Fatal("invalid consumer/threshold queried database")
		}
	}
}

func TestConsumerLagUsesConsumerEventRangeAndReadOnlySnapshot(t *testing.T) {
	now := time.Now().UTC()
	old := now.Add(-2 * time.Minute)
	query := &lagFixtureQuery{row: lagFixtureRow{values: map[int]any{0: now, 1: int64(3), 2: int64(7), 3: &old, 4: &old, 7: int64(2), 8: int64(1)}}}
	r, err := readConsumerLag(context.Background(), query, lagOptions())
	if err != nil || r.State != "degraded" || r.Pending != 3 || r.Processed != 7 || r.OldestPendingAge != 2*time.Minute || r.RetryWait != 2 || r.Dead != 1 || query.calls != 1 || query.args[0] != "fixture.consumer" || !reflect.DeepEqual(query.args[1], []string{"fixture.event"}) || query.deadline.IsZero() || time.Until(query.deadline) > 5*time.Second {
		t.Fatal("consumer-specific aggregate or deadline changed", r, err)
	}
	for _, forbidden := range []string{"published_at", "FOR UPDATE", "SKIP LOCKED", "INSERT INTO", "UPDATE jobs", "payload"} {
		if strings.Contains(query.sql, forbidden) {
			t.Fatal("lag query is not metadata-only read-only", forbidden)
		}
	}
	if !strings.Contains(query.sql, "p.consumer=$1") || !strings.Contains(query.sql, "e.event_type=ANY($2::text[])") {
		t.Fatal("consumer scope missing")
	}
}

func TestConsumerLagFailureNoHistoryFutureAndClaimDelay(t *testing.T) {
	now := time.Now().UTC()
	future, old := now.Add(time.Hour), now.Add(-2*time.Minute)
	for _, tc := range []struct {
		values map[int]any
		state  string
		claim  time.Duration
	}{
		{map[int]any{0: now}, "unknown", 0},
		{map[int]any{0: now, 2: int64(1), 4: &old}, "observed", 0},
		{map[int]any{0: now, 1: int64(1), 3: &future}, "observed", 0},
		{map[int]any{0: now, 2: int64(1), 4: &old, 12: &old}, "degraded", 2 * time.Minute},
		{map[int]any{0: now, 2: int64(1), 4: &old, 14: int64(1)}, "unknown", 0},
		{map[int]any{0: now, 11: int64(1)}, "degraded", 0},
	} {
		query := &lagFixtureQuery{row: lagFixtureRow{values: tc.values}}
		r, err := readConsumerLag(context.Background(), query, lagOptions())
		if err != nil || r.State != tc.state || r.ClaimDelay != tc.claim || r.OldestPendingAge < 0 {
			t.Fatal("progress/unknown age semantics", r, err)
		}
	}
	query := &lagFixtureQuery{row: lagFixtureRow{values: map[int]any{0: now, 1: int64(100)}, err: context.DeadlineExceeded}}
	r, err := readConsumerLag(context.Background(), query, lagOptions())
	if !errors.Is(err, context.DeadlineExceeded) || r.State != "unknown" || r.Pending != 0 || r.ObservedAt != nil {
		t.Fatal("failed query leaked partial success", r, err)
	}
}
