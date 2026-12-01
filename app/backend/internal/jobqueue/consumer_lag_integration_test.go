package jobqueue

import (
	"context"
	"net/url"
	"os"
	"strings"
	"testing"
	"time"

	"copypaste.hk/platform/internal/core"
	"copypaste.hk/platform/internal/platform"
	"copypaste.hk/platform/migrations"
	"github.com/jackc/pgx/v5"
	"github.com/jackc/pgx/v5/pgxpool"
)

// This is a native, isolated PostgreSQL fixture, not a production diagnostic.
// No cluster is started here; the unified backend runner owns its lifecycle.
func newConsumerLagPGFixture(t *testing.T) *pgxpool.Pool {
	t.Helper()
	connection := os.Getenv("CP_TEST_ADMIN_URL")
	if connection == "" {
		t.Skip("isolated PostgreSQL not configured; run the unified native backend batch")
	}
	parsed, err := url.Parse(connection)
	if os.Getenv("CP_ENV") != "test" || err != nil || parsed.Hostname() != "127.0.0.1" || parsed.Path != "/postgres" || parsed.Port() == "" {
		t.Fatal("consumer lag fixture requires the explicit isolated loopback test administrator")
	}
	ctx, cancel := context.WithTimeout(context.Background(), 10*time.Minute)
	defer cancel()
	admin, err := pgx.Connect(ctx, connection)
	if err != nil {
		t.Fatal("cannot connect isolated lag fixture administrator")
	}
	defer admin.Close(context.Background())
	name := "cp_lag_test_" + strings.ReplaceAll(core.NewID(), "-", "")
	if _, err = admin.Exec(ctx, "CREATE DATABASE "+pgx.Identifier{name}.Sanitize()); err != nil {
		t.Fatal("cannot create isolated lag fixture database")
	}
	t.Cleanup(func() {
		ctx, cancel := context.WithTimeout(context.Background(), 10*time.Minute)
		defer cancel()
		if !strings.HasPrefix(name, "cp_lag_test_") || len(name) != 44 {
			t.Error("refusing unsafe lag fixture cleanup")
			return
		}
		admin, err := pgx.Connect(ctx, connection)
		if err != nil {
			t.Error("cannot connect lag fixture cleanup administrator")
			return
		}
		defer admin.Close(ctx)
		if _, err = admin.Exec(ctx, "DROP DATABASE "+pgx.Identifier{name}.Sanitize()+" WITH (FORCE)"); err != nil {
			t.Error("cannot drop owned lag fixture database")
		}
	})
	parsed.Path = "/" + name
	if err = migrations.Apply(ctx, parsed.String()); err != nil {
		t.Fatal("cannot migrate isolated lag fixture database", err)
	}
	pool, err := platform.OpenDatabase(ctx, parsed.String())
	if err != nil {
		t.Fatal("cannot open isolated lag fixture database")
	}
	t.Cleanup(pool.Close)
	return pool
}

func TestConsumerLagPostgreSQL(t *testing.T) {
	// Explicitly exercise default-off before opt-in; do not inherit telemetry
	// settings from the runner into the default-preservation assertion.
	t.Setenv("CP_OBSERVABILITY_ENABLED", "")
	t.Setenv("CP_OBSERVABILITY_SAMPLE_EVERY", "")
	pool := newConsumerLagPGFixture(t)
	if platform.ReadDatabaseObservation(pool).Enabled {
		t.Fatal("database observation did not default off")
	}
	ctx, cancel := context.WithTimeout(context.Background(), 30*time.Second)
	defer cancel()
	org := core.NewID()
	if _, err := pool.Exec(ctx, "INSERT INTO organizations(id,name) VALUES($1,'Synthetic lag fixture')", org); err != nil {
		t.Fatal(err)
	}
	now := time.Now().UTC().Truncate(time.Second)
	var events []string
	for _, event := range []struct {
		kind      string
		age       time.Duration
		schema    int
		published bool
	}{
		{"fixture.event", 4 * time.Minute, 1, true},
		{"fixture.event", 3 * time.Minute, 1, false},
		{"fixture.event", 2 * time.Minute, 1, false},
		{"fixture.event", time.Minute, 1, false},
		{"fixture.event", 2 * time.Minute, 2, false},
		{"fixture.unrelated", time.Hour, 1, false},
	} {
		id := core.NewID()
		events = append(events, id)
		var published *time.Time
		if event.published {
			published = &now
		}
		if _, err := pool.Exec(ctx, `INSERT INTO outbox_events(id,org_id,event_type,schema_version,aggregate_type,aggregate_id,aggregate_version,payload,request_id,occurred_at,published_at)
            VALUES($1,$2,$3,$4,'fixture',$1,1,'{"private":"synthetic-secret"}','fixture-request',$5,$6)`,
			id, org, event.kind, event.schema, now.Add(-event.age), published); err != nil {
			t.Fatal(err)
		}
	}
	var jobs []string
	for i, state := range []string{"succeeded", "retry_wait", "dead"} {
		id := core.NewID()
		jobs = append(jobs, id)
		if _, err := pool.Exec(ctx, `INSERT INTO jobs(id,org_id,kind,lane,dedup_key,payload,state,available_at,updated_at)
            VALUES($1::uuid,$2::uuid,'fixture.job','fixture',($1::uuid)::text,'{}',$3,$4,$5)`, id, org, state, now.Add(-3*time.Minute), now.Add(-time.Minute)); err != nil {
			t.Fatal(err)
		}
		if _, err := pool.Exec(ctx, "INSERT INTO processed_events(consumer,event_id,result_ref,processed_at) VALUES('fixture.consumer',$1,$2,$3)", events[i+1], id, now.Add(-time.Minute)); err != nil {
			t.Fatal(err)
		}
	}
	// Another consumer's delivery does not remove this consumer's pending event.
	if _, err := pool.Exec(ctx, "INSERT INTO processed_events(consumer,event_id,result_ref,processed_at) VALUES('fixture.other',$1,$2,$3)", events[0], jobs[0], now); err != nil {
		t.Fatal(err)
	}
	options := lagOptions()
	lag, err := (Queue{DB: pool}).ConsumerLag(ctx, options)
	if err != nil || lag.Pending != 2 || lag.Processed != 3 || lag.Succeeded != 1 || lag.RetryWait != 1 || lag.Dead != 1 || lag.State != "degraded" || lag.MissingJobReferences != 0 || lag.LastJobSucceededAt == nil || lag.OldestPendingAt == nil || !lag.OldestPendingAt.Equal(now.Add(-4*time.Minute)) || lag.OldestPendingAge < 4*time.Minute || lag.ClaimDelay < 3*time.Minute {
		t.Fatal("consumer/EventTypes/processed/job lag projection changed", lag, err)
	}
	options.Consumer.Name = "fixture.other"
	other, err := (Queue{DB: pool}).ConsumerLag(ctx, options)
	if err != nil || other.Pending != 4 || other.Processed != 1 || other.Succeeded != 1 || other.Dead != 0 {
		t.Fatal("consumer identities merged", other, err)
	}
	options.Consumer.Name, options.Consumer.EventTypes = "fixture.empty", []string{"fixture.absent"}
	empty, err := (Queue{DB: pool}).ConsumerLag(ctx, options)
	if err != nil || empty.Pending != 0 || empty.State != "unknown" || empty.LastProcessedAt != nil || empty.OldestPendingAt != nil {
		t.Fatal("no history invented a heartbeat", empty, err)
	}
	options.Enabled = false
	disabled, err := (Queue{}).ConsumerLag(ctx, options)
	if err != nil || disabled.State != "disabled" || disabled.ObservedAt != nil {
		t.Fatal("disabled consumer queried database", disabled, err)
	}
	var eventCount, processedCount, jobCount int64
	if err = pool.QueryRow(ctx, "SELECT (SELECT count(*) FROM outbox_events),(SELECT count(*) FROM processed_events),(SELECT count(*) FROM jobs)").Scan(&eventCount, &processedCount, &jobCount); err != nil {
		t.Fatal(err)
	}
	if eventCount != 6 || processedCount != 4 || jobCount != 3 {
		t.Fatal("lag helper changed business queue records")
	}
}
