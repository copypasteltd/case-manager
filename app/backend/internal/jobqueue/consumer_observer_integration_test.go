package jobqueue

import (
	"bytes"
	"context"
	"encoding/json"
	"log/slog"
	"strings"
	"testing"
	"time"

	"copypaste.hk/platform/internal/core"
)

// Native isolated PG is owned by the unified runner. This static descriptor is
// fixture-only; cmd tests bind the actual notification.Consumer without a cycle.
func TestOptimization179ConsumerObservation(t *testing.T) {
	t.Setenv("CP_OBSERVABILITY_ENABLED", "")
	t.Setenv("CP_OBSERVABILITY_SAMPLE_EVERY", "")
	pool := newConsumerObserverMinimalPGFixture(t)
	ctx, cancel := context.WithTimeout(context.Background(), 30*time.Second)
	defer cancel()
	org := core.NewID()
	private := []string{org, "synthetic-private-payload", "synthetic-private-request", "fixture.other"}
	if _, err := pool.Exec(ctx, "INSERT INTO organizations(id,name) VALUES($1,'Synthetic observer fixture')", org); err != nil {
		t.Fatal("observer organization fixture failed")
	}
	now := time.Now().UTC().Truncate(time.Second)
	var pending string
	for i, state := range []string{"queued", "running", "retry_wait", "dead", "succeeded", "cancelled", "pending", "unsupported", "missing", "unrelated"} {
		event := core.NewID()
		private = append(private, event)
		kind, schema := "fixture.event", 1
		if state == "unsupported" {
			schema = 2
		}
		if state == "unrelated" {
			kind = "fixture.unrelated"
		}
		if _, err := pool.Exec(ctx, `INSERT INTO outbox_events(id,org_id,event_type,schema_version,aggregate_type,aggregate_id,aggregate_version,payload,request_id,occurred_at,published_at)
            VALUES($1,$2,$3,$4,'fixture',$1,1,'{"private":"synthetic-private-payload"}','synthetic-private-request',$5,$6)`,
			event, org, kind, schema, now.Add(-6*time.Minute), now); err != nil {
			t.Fatal("observer event fixture failed")
		}
		if state == "pending" {
			pending = event
			continue
		}
		if state == "unsupported" || state == "unrelated" {
			continue
		}
		job := core.NewID()
		private = append(private, job)
		if state != "missing" {
			var lease *time.Time
			var owner *string
			if state == "running" {
				expired, name := now.Add(-time.Minute), "fixture-owner"
				lease, owner = &expired, &name
			}
			if _, err := pool.Exec(ctx, `INSERT INTO jobs(id,org_id,kind,lane,dedup_key,payload,state,available_at,lease_until,lease_owner,updated_at)
                VALUES($1::uuid,$2::uuid,'fixture.job','fixture',($1::uuid)::text,'{"private":"synthetic-private-payload"}',$3,$4,$5,$6,$7)`,
				job, org, state, now.Add(-3*time.Minute), lease, owner, now.Add(-time.Minute)); err != nil {
				t.Fatal("observer linked job fixture failed", i)
			}
		}
		if _, err := pool.Exec(ctx, "INSERT INTO processed_events(consumer,event_id,result_ref,processed_at) VALUES('fixture.observer',$1,$2,$3)", event, job, now.Add(-time.Minute)); err != nil {
			t.Fatal("observer processed fixture failed")
		}
	}
	// Another consumer's successful receipt cannot remove this consumer's pending work.
	if _, err := pool.Exec(ctx, "INSERT INTO processed_events(consumer,event_id,processed_at) VALUES('fixture.other',$1,$2)", pending, now); err != nil {
		t.Fatal("other consumer fixture failed")
	}
	unchanged := func(t *testing.T) string {
		t.Helper()
		var e, p, j int64
		var eh, ph, jh string
		if err := pool.QueryRow(ctx, `SELECT
            (SELECT count(*) FROM outbox_events),(SELECT count(*) FROM processed_events),(SELECT count(*) FROM jobs),
            (SELECT md5(coalesce(string_agg(row_to_json(e)::text,'' ORDER BY id),'')) FROM outbox_events e),
            (SELECT md5(coalesce(string_agg(row_to_json(p)::text,'' ORDER BY consumer,event_id),'')) FROM processed_events p),
            (SELECT md5(coalesce(string_agg(row_to_json(j)::text,'' ORDER BY id),'')) FROM jobs j)`).Scan(&e, &p, &j, &eh, &ph, &jh); err != nil {
			t.Fatal("observer readonly fixture snapshot failed")
		}
		if e != 10 || p != 8 || j != 6 {
			t.Fatal("observer changed queue counts")
		}
		return eh + ph + jh
	}
	before := unchanged(t)
	for _, scenario := range []string{"linked_states", "no_history", "disabled"} {
		t.Run(scenario, func(t *testing.T) {
			options := consumerObserverOptions()
			if scenario == "no_history" {
				options.Consumer.EventTypes = []string{"fixture.absent"}
			}
			if scenario == "disabled" {
				options.Enabled = false
			}
			reads := 0
			var b bytes.Buffer
			observer, err := NewConsumerObserver(options, func(child context.Context, got ConsumerLagOptions) (ConsumerLagSnapshot, error) {
				reads++
				return (Queue{DB: pool}).ConsumerLag(child, got)
			}, slog.New(slog.NewJSONHandler(&b, nil)))
			if err != nil {
				t.Fatal("observer setup failed")
			}
			attempted := observer.Sample(ctx)
			logCount := 0
			if scenario == "disabled" {
				if attempted || reads != 0 || b.Len() != 0 {
					t.Fatal("disabled observer had effects")
				}
			} else {
				if !attempted || reads != 1 || observer.Sample(ctx) {
					t.Fatal("observer did not limit per-minute reads")
				}
				r := consumerObservationRecord(t, &b, true)
				logCount = 1
				if r["sample_status"] != "observed" || r["sample_error"] != "none" {
					t.Fatal("snapshot read failed")
				}
				if scenario == "linked_states" {
					for _, key := range []string{"queued", "running", "retry_wait", "dead", "succeeded", "cancelled", "expired_leases", "missing_job_references"} {
						if r[key] != float64(1) {
							t.Fatal("linked job count changed", key)
						}
					}
					if r["pending"] != float64(2) || r["processed"] != float64(7) || r["source_state"] != "degraded" || r["oldest_pending_age_ms"].(float64) < 360000 || r["claim_delay_ms"].(float64) < 180000 || r["last_processed_at"] == nil || r["last_job_succeeded_at"] == nil {
						t.Fatal("consumer scoped aggregate changed")
					}
				} else if r["source_state"] != "unknown" || r["pending"] != float64(0) || r["processed"] != float64(0) || r["last_processed_at"] != nil || r["last_job_succeeded_at"] != nil {
					t.Fatal("no history invented healthy heartbeat")
				}
				if r["observed_at"] == nil {
					t.Fatal("PG observation timestamp absent")
				}
				for _, secret := range private {
					if strings.Contains(b.String(), secret) {
						t.Fatal("observer leaked private identity/payload")
					}
				}
			}
			readonly := before == unchanged(t)
			if !readonly {
				t.Fatal("observer wrote queue records")
			}
			measurement, err := json.Marshal(map[string]any{"kind": "consumer_observation", "case": "C179-01", "scenario": scenario, "read_count": reads, "log_count": logCount, "readonly": readonly})
			if err != nil {
				t.Fatal("invalid bounded observation measurement")
			}
			t.Log("MEASUREMENT179 " + string(measurement))
		})
	}
}
