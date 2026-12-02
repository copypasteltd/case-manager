package httpapi

import (
	"context"
	"encoding/json"
	"fmt"
	"testing"
	"time"

	"copypaste.hk/platform/internal/core"
	"copypaste.hk/platform/internal/finance"
	"copypaste.hk/platform/internal/party"
	"copypaste.hk/platform/internal/platform"
	"github.com/jackc/pgx/v5"
)

var optimization175SchedulerZones = [3]string{"Asia/Hong_Kong", "America/Los_Angeles", "Pacific/Kiritimati"}

type optimization175SchedulerMeasurement struct {
	Kind                  string `json:"kind"`
	Scenario              string `json:"scenario"`
	Subscriptions         int `json:"subscriptions"`
	OrgCount              int `json:"org_count"`
	MultiOrgSupported     bool `json:"multi_org_supported"`
	MultiOrgMeasurement   string `json:"multi_org_measurement"`
	Call                  int `json:"call"`
	WallNS                int64 `json:"wall_ns"`
	SQLClientObserved     uint64 `json:"sql_client_observed"`
	Enqueued              int `json:"enqueued"`
	LimitReached          bool `json:"limit_reached"`
	OrgJobCounts          [1]int `json:"org_job_counts"`
	Unserved              int `json:"unserved"`
	Timezones             [3]string `json:"timezones"`
	TimezoneSubscriptions [3]int `json:"timezone_subscriptions"`
	TimezoneJobCounts     [3]int `json:"timezone_job_counts"`
	TimezoneUnserved      [3]int `json:"timezone_unserved"`
	DuplicateJobs         int `json:"duplicate_jobs"`
	LocalDatesStable      bool `json:"local_dates_stable"`
	ContinuousNewLoad     bool `json:"continuous_new_load"`
}

// This measures the original scheduler, not an alternative query or tuned pool.
// Schema 137 organizations.singleton is UNIQUE and CHECK(singleton); Bootstrap
// also rejects an initialized database. Three organizations cannot be seeded
// legally here. Timezone groups below are NOT organizations or a fairness proof.
func TestOptimization175SubscriptionSchedulerBaseline(t *testing.T) {
	t.Setenv("CP_OBSERVABILITY_ENABLED", "true")
	t.Setenv("CP_OBSERVABILITY_SAMPLE_EVERY", "1")
	for _, tc := range []struct {
		name   string
		counts [3]int
	}{
		{"even_999", [3]int{333, 333, 333}},
		{"even_1000", [3]int{334, 333, 333}},
		{"even_1001", [3]int{334, 334, 333}},
		{"skew_1500", [3]int{1200, 150, 150}},
	} {
		t.Run(tc.name, func(t *testing.T) {
			f := setup(t) // Explicit new database, never development data.
			ctx := context.Background()
			if o := platform.ReadDatabaseObservation(f.api.DB); !o.Enabled || o.SampleEvery != 1 {
				t.Fatal("scheduler measurement requires enabled SQL client observation")
			}
			dates := func() [3]string {
				t.Helper()
				var d [3]string
				err := f.owner.QueryRow(ctx, `SELECT (n AT TIME ZONE $1)::date::text,(n AT TIME ZONE $2)::date::text,(n AT TIME ZONE $3)::date::text FROM (SELECT clock_timestamp() n) observed`, optimization175SchedulerZones[0], optimization175SchedulerZones[1], optimization175SchedulerZones[2]).Scan(&d[0], &d[1], &d[2])
				if err != nil {
					t.Fatal("cannot observe actual database local dates")
				}
				return d
			}
			day := dates()
			optimization175SeedScheduler(t, f, day, tc.counts)
			total := tc.counts[0] + tc.counts[1] + tc.counts[2]
			var seeded, orgs, priorJobs int
			var facts [3]int
			if err := f.owner.QueryRow(ctx, `SELECT (SELECT count(*) FROM subscriptions WHERE state='active'),(SELECT count(*) FROM organizations),(SELECT count(*) FROM jobs),(SELECT count(*) FROM subscription_prices),(SELECT count(*) FROM subscription_events),(SELECT count(*) FROM outbox_events)`).Scan(&seeded, &orgs, &priorJobs, &facts[0], &facts[1], &facts[2]); err != nil || seeded != total || orgs != 1 || priorJobs != 0 || facts[0] != total || facts[1] != 2*total {
				t.Fatal("synthetic seed counts differ from the declared scenario")
			}
			service := &finance.Service{DB: f.api.DB}
			served := 0
			// Observe bounded repeated calls on a finite seed. Tail progress is a
			// measurement, not a required gain or proof against continuous arrivals.
			for call := 1; call <= (total+999)/1000+1; call++ {
				if dates() != day {
					t.Fatal("local midnight crossed during setup or between calls; measurement rejected")
				}
				observed, observation := platform.ObserveRequestDatabase(ctx)
				started := time.Now()
				out, err := service.ScheduleSubscriptions(observed)
				elapsed := time.Since(started).Nanoseconds()
				metrics := observation.Snapshot()
				if dates() != day {
					t.Fatal("local midnight crossed inside scheduler; measurement rejected")
				}
				if err != nil {
					t.Fatal("original subscription scheduler failed")
				}
				m := optimization175SchedulerMeasurement{Kind: "subscription_scheduler", Scenario: tc.name, Subscriptions: total, OrgCount: 1, MultiOrgMeasurement: "not_applicable_schema_singleton", Call: call, WallNS: elapsed, Enqueued: out.Enqueued, LimitReached: out.LimitReached, Timezones: optimization175SchedulerZones, TimezoneSubscriptions: tc.counts, LocalDatesStable: true}
				for _, metric := range metrics {
					if metric.Operation == "sql_client" {
						m.SQLClientObserved = metric.Observed
					}
				}
				// Counts/oracles and date probes use the unobserved context, outside
				// both timer and per-call counters. Only bounded safe fields are logged.
				var jobs, unique, invalid int
				err = f.owner.QueryRow(ctx, `SELECT count(j.id),count(DISTINCT j.payload->>'subscription_id'),
                    count(j.id) FILTER(WHERE r.payload->>'timezone'=$2),count(j.id) FILTER(WHERE r.payload->>'timezone'=$3),count(j.id) FILTER(WHERE r.payload->>'timezone'=$4),
                    count(j.id) FILTER(WHERE s.id IS NULL OR j.payload->>'configuration_revision_id' IS DISTINCT FROM r.id::text
                        OR j.payload->>'configuration_hash' IS DISTINCT FROM r.content_hash OR j.payload->>'control_version' IS DISTINCT FROM '2'
                        OR j.payload->>'business_date' IS DISTINCT FROM CASE r.payload->>'timezone' WHEN $2 THEN $5 WHEN $3 THEN $6 WHEN $4 THEN $7 END
                        OR j.payload->>'window' IS DISTINCT FROM 'forward' OR j.payload->>'from' IS DISTINCT FROM r.payload->>'first_charge_date'
                        OR j.payload->>'to' IS DISTINCT FROM ((j.payload->>'business_date')::date+366)::text
                        OR j.lane<>'finance' OR j.payload_version<>1 OR j.max_attempts<>8 OR j.state<>'queued')
                    FROM jobs j LEFT JOIN subscriptions s ON s.org_id=j.org_id AND s.id::text=j.payload->>'subscription_id'
                    LEFT JOIN subscription_revisions r ON r.org_id=s.org_id AND r.id=s.current_revision_id
                    WHERE j.org_id=$1 AND j.kind='subscription.generate.v1'`, f.org, optimization175SchedulerZones[0], optimization175SchedulerZones[1], optimization175SchedulerZones[2], day[0], day[1], day[2]).Scan(&jobs, &unique, &m.TimezoneJobCounts[0], &m.TimezoneJobCounts[1], &m.TimezoneJobCounts[2], &invalid)
				if err != nil || jobs-served != out.Enqueued || unique != jobs || invalid != 0 || m.SQLClientObserved == 0 || out.Enqueued < 0 || out.Enqueued > 1000 {
					t.Fatal("scheduler job count, fixed-input, dedup or observation oracle failed")
				}
				var after [3]int
				if err := f.owner.QueryRow(ctx, `SELECT (SELECT count(*) FROM subscription_prices),(SELECT count(*) FROM subscription_events),(SELECT count(*) FROM outbox_events)`).Scan(&after[0], &after[1], &after[2]); err != nil || after != facts {
					t.Fatal("scheduling changed fixed price/event/outbox facts")
				}
				served = jobs
				m.OrgJobCounts, m.Unserved, m.DuplicateJobs = [1]int{jobs}, total-unique, jobs-unique
				for i := range tc.counts {
					m.TimezoneUnserved[i] = tc.counts[i] - m.TimezoneJobCounts[i]
					if m.TimezoneUnserved[i] < 0 {
						t.Fatal("timezone finite-seed progress count mismatch")
					}
				}
				raw, err := json.Marshal(m)
				if err != nil || len(raw) > 2048 {
					t.Fatal("bounded scheduler measurement encoding failed")
				}
				t.Logf("MEASUREMENT175 %s", raw)
			}
		})
	}
}

func optimization175SeedScheduler(t *testing.T, f *fixture, dates [3]string, counts [3]int) {
	t.Helper()
	ctx := context.Background()
	for _, key := range []string{"subscription_manager", "party_manager"} {
		if _, err := f.owner.Exec(ctx, `INSERT INTO role_bindings(id,org_id,user_id,role_id,scope_type,classification_ceiling) SELECT $1,$2,$3,id,'org','internal' FROM roles WHERE org_id=$2 AND key=$4`, core.NewID(), f.org, f.alice, key); err != nil {
			t.Fatal("cannot bind isolated scheduler seed roles")
		}
	}
	f.aliceToken = memberMFAToken(f, "alice", "android")
	r, v := f.request("POST", "/v1/parties", f.aliceToken, core.NewID(), party.Create{Content: party.Content{Name: "Synthetic scheduler supplier", Kind: "organization", Relationships: []string{"supplier"}}, Classification: "internal", Reason: "isolated scheduler baseline"}, nil)
	if r.Code != 201 {
		t.Fatalf("synthetic scheduler supplier HTTP=%d", r.Code)
	}
	supplier := data[party.Party](t, v)
	var templates [3]finance.Subscription
	for i, zone := range optimization175SchedulerZones {
		date, err := time.Parse(time.DateOnly, dates[i])
		if err != nil {
			t.Fatal("invalid observed local date")
		}
		first, one, cycle := date.AddDate(0, 0, 1).Format(time.DateOnly), 1, "custom"
		content := finance.SubscriptionContent{Product: "Synthetic scheduler subscription", Supplier: &finance.PartyRef{PartyID: supplier.ID, RevisionID: supplier.CurrentRevisionID}, OwnerID: &f.alice, Category: "scheduler175", StartDate: &dates[i], FirstChargeDate: &first, Cycle: &cycle, CustomIntervalDays: &one, Timezone: zone, RenewalMode: "manual", VendorState: "unknown", ReminderDays: []int{}, VendorEvidenceVersionIDs: []string{}, Prices: []finance.SubscriptionPriceInput{{EffectiveFrom: first, Currency: "HKD", Amount: "1", Plan: "Synthetic daily plan"}}}
		r, v = f.request("POST", "/v1/subscriptions", f.aliceToken, core.NewID(), finance.SubscriptionCreate{SubscriptionContent: content, SourceKey: "synthetic:" + core.NewID(), Classification: "internal", Reason: "isolated legal scheduler template"}, nil)
		if r.Code != 201 {
			t.Fatalf("synthetic scheduler template HTTP=%d", r.Code)
		}
		sub := data[finance.Subscription](t, v)
		r, v = f.request("POST", "/v1/subscriptions/"+sub.ID+"/transition", f.aliceToken, core.NewID(), finance.SubscriptionTransition{Base: finance.Base{ExpectedVersion: sub.Version, RevisionID: sub.CurrentRevisionID, ContentHash: sub.ContentHash, Reason: "activate isolated scheduler template"}, Action: "activate", VendorEvidenceVersionIDs: []string{}}, nil)
		if r.Code != 200 {
			t.Fatalf("synthetic scheduler activation HTTP=%d", r.Code)
		}
		templates[i] = data[finance.Subscription](t, v)
		raw, err := json.Marshal(templates[i].SubscriptionContent)
		if err != nil || templates[i].Version != 2 || templates[i].State != "active" || core.Digest(raw) != templates[i].ContentHash {
			t.Fatal("legal scheduler template snapshot/hash mismatch")
		}
	}
	tx, err := f.owner.Begin(ctx)
	if err != nil {
		t.Fatal("cannot begin isolated scheduler cloning")
	}
	defer tx.Rollback(ctx)
	batch, ordinal := &pgx.Batch{}, 0
	for i, template := range templates {
		for n := 1; n < counts[i]; n++ {
			ordinal++
			// Deterministic synthetic IDs order timezone groups without changing
			// scheduler ordering. They and all source keys remain private to DB.
			id, revision := fmt.Sprintf("00000175-0000-4000-8000-%012x", ordinal), core.NewID()
			batch.Queue(`INSERT INTO subscriptions(id,org_id,source_key,project_id,creator_id,classification,state,current_revision_id,version) SELECT $1,org_id,$3,project_id,creator_id,classification,state,$2,version FROM subscriptions WHERE org_id=$4 AND id=$5`, id, revision, "synthetic:"+id, f.org, template.ID)
			// Hashes commit content, not row identity: copy the exact API-normalized
			// snapshot/hash and prices, with new immutable revision/event identities.
			batch.Queue(`INSERT INTO subscription_revisions(id,org_id,subscription_id,seq,payload,content_hash,author_id,reason) SELECT $2,org_id,$1,1,payload,content_hash,author_id,reason FROM subscription_revisions WHERE org_id=$3 AND id=$4 AND seq=1`, id, revision, f.org, template.CurrentRevisionID)
			batch.Queue(`INSERT INTO subscription_prices(id,org_id,revision_id,position,effective_from,effective_to,currency,amount,plan) SELECT gen_random_uuid(),org_id,$1,position,effective_from,effective_to,currency,amount,plan FROM subscription_prices WHERE org_id=$2 AND revision_id=$3`, revision, f.org, template.CurrentRevisionID)
			batch.Queue(`INSERT INTO subscription_events(id,org_id,subscription_id,subscription_version,revision_id,kind,state,actor_id,session_id,mfa_verified_at,reason) SELECT gen_random_uuid(),org_id,$1,subscription_version,$2,kind,state,actor_id,session_id,mfa_verified_at,reason FROM subscription_events WHERE org_id=$3 AND subscription_id=$4 ORDER BY subscription_version`, id, revision, f.org, template.ID)
		}
	}
	if err = tx.SendBatch(ctx, batch).Close(); err != nil {
		t.Fatal("isolated scheduler cloning rejected by database")
	}
	// All original immediate/deferred constraints, human-session/MFA checks,
	// two-event lifecycle journals and normalized-price checks stay enabled.
	if err = tx.Commit(ctx); err != nil {
		t.Fatal("isolated scheduler seed failed immutable journal constraints")
	}
}
