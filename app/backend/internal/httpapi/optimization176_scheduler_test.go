package httpapi

import (
	"context"
	"encoding/json"
	"fmt"
	"strings"
	"testing"
	"time"

	"copypaste.hk/platform/internal/core"
	"copypaste.hk/platform/internal/finance"
	"copypaste.hk/platform/internal/jobqueue"
	"copypaste.hk/platform/internal/party"
	"copypaste.hk/platform/internal/platform"
	"github.com/jackc/pgx/v5"
	"github.com/jackc/pgx/v5/pgxpool"
)

var optimization176SchedulerZones = [3]string{"Asia/Hong_Kong", "America/Los_Angeles", "Pacific/Kiritimati"}

type optimization176SchedulerMeasurement struct {
	Kind                  string    `json:"kind"`
	Scenario              string    `json:"scenario"`
	Subscriptions         int       `json:"subscriptions"`
	OrgCount              int       `json:"org_count"`
	MultiOrgSupported     bool      `json:"multi_org_supported"`
	MultiOrgMeasurement   string    `json:"multi_org_measurement"`
	Call                  int       `json:"call"`
	WallNS                int64     `json:"wall_ns"`
	SQLClientObserved     uint64    `json:"sql_client_observed"`
	Enqueued              int       `json:"enqueued"`
	LimitReached          bool      `json:"limit_reached"`
	OrgJobCounts          [1]int    `json:"org_job_counts"`
	Unserved              int       `json:"unserved"`
	Timezones             [3]string `json:"timezones"`
	TimezoneSubscriptions [3]int    `json:"timezone_subscriptions"`
	TimezoneJobCounts     [3]int    `json:"timezone_job_counts"`
	TimezoneUnserved      [3]int    `json:"timezone_unserved"`
	DuplicateJobs         int       `json:"duplicate_jobs"`
	LocalDatesStable      bool      `json:"local_dates_stable"`
	ContinuousNewLoad     bool      `json:"continuous_new_load"`
}

// This repeats the 175 finite-seed measurement with private org/control projection.
// SQL reductions are measured here; no wall-time ratio is a pass criterion.
// Schema 137 organizations.singleton is UNIQUE and CHECK(singleton); Bootstrap
// also rejects an initialized database. Three organizations cannot be seeded
// legally here. Timezone groups below are NOT organizations or a fairness proof.
func TestOptimization176SubscriptionSchedulerProjection(t *testing.T) {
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
				err := f.owner.QueryRow(ctx, `SELECT (n AT TIME ZONE $1)::date::text,(n AT TIME ZONE $2)::date::text,(n AT TIME ZONE $3)::date::text FROM (SELECT clock_timestamp() n) observed`, optimization176SchedulerZones[0], optimization176SchedulerZones[1], optimization176SchedulerZones[2]).Scan(&d[0], &d[1], &d[2])
				if err != nil {
					t.Fatal("cannot observe actual database local dates")
				}
				return d
			}
			day := dates()
			optimization176SeedScheduler(t, f, day, tc.counts)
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
					t.Fatal("projected subscription scheduler failed")
				}
				m := optimization176SchedulerMeasurement{Kind: "subscription_scheduler", Scenario: tc.name, Subscriptions: total, OrgCount: 1, MultiOrgMeasurement: "not_applicable_schema_singleton", Call: call, WallNS: elapsed, Enqueued: out.Enqueued, LimitReached: out.LimitReached, Timezones: optimization176SchedulerZones, TimezoneSubscriptions: tc.counts, LocalDatesStable: true}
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
                    WHERE j.org_id=$1 AND j.kind='subscription.generate.v1'`, f.org, optimization176SchedulerZones[0], optimization176SchedulerZones[1], optimization176SchedulerZones[2], day[0], day[1], day[2]).Scan(&jobs, &unique, &m.TimezoneJobCounts[0], &m.TimezoneJobCounts[1], &m.TimezoneJobCounts[2], &invalid)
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
				t.Logf("MEASUREMENT176 %s", raw)
			}
		})
	}
}

func optimization176SeedScheduler(t *testing.T, f *fixture, dates [3]string, counts [3]int) {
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
	for i, zone := range optimization176SchedulerZones {
		date, err := time.Parse(time.DateOnly, dates[i])
		if err != nil {
			t.Fatal("invalid observed local date")
		}
		first, one, cycle := date.AddDate(0, 0, 1).Format(time.DateOnly), 1, "custom"
		content := finance.SubscriptionContent{Product: "Synthetic scheduler subscription", Supplier: &finance.PartyRef{PartyID: supplier.ID, RevisionID: supplier.CurrentRevisionID}, OwnerID: &f.alice, Category: "scheduler176", StartDate: &dates[i], FirstChargeDate: &first, Cycle: &cycle, CustomIntervalDays: &one, Timezone: zone, RenewalMode: "manual", VendorState: "unknown", ReminderDays: []int{}, VendorEvidenceVersionIDs: []string{}, Prices: []finance.SubscriptionPriceInput{{EffectiveFrom: first, Currency: "HKD", Amount: "1", Plan: "Synthetic daily plan"}}}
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
			id, revision := fmt.Sprintf("00000176-0000-4000-8000-%012x", ordinal), core.NewID()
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

// This tracer belongs only to an isolated test pool. The callback runs after the
// first candidate statement has been consumed, before its per-item clock/enqueue.
// No production hook, global state, clock override or disabled constraint is used.
type optimization176SchedulerProjectionKey struct{}

type optimization176SchedulerTrace struct {
	afterProjection func()
	fired           bool
	projections     int
	clocks          int
	begins          int
	commits         int
	rollbacks       int
}

func (tr *optimization176SchedulerTrace) TraceQueryStart(ctx context.Context, _ *pgx.Conn, in pgx.TraceQueryStartData) context.Context {
	if strings.Contains(in.SQL, "control.control_version") && strings.Contains(in.SQL, "ORDER BY s.org_id,s.id LIMIT 1001") {
		tr.projections++
		return context.WithValue(ctx, optimization176SchedulerProjectionKey{}, true)
	}
	switch strings.ToLower(in.SQL) {
	case "select clock_timestamp()":
		tr.clocks++
	case "begin":
		tr.begins++
	case "commit":
		tr.commits++
	case "rollback":
		tr.rollbacks++
	}
	return ctx
}

func (tr *optimization176SchedulerTrace) TraceQueryEnd(ctx context.Context, _ *pgx.Conn, in pgx.TraceQueryEndData) {
	projection, _ := ctx.Value(optimization176SchedulerProjectionKey{}).(bool)
	if projection && in.Err == nil && !tr.fired && tr.afterProjection != nil {
		tr.fired = true
		tr.afterProjection()
	}
}

func optimization176TracedScheduler(t *testing.T, f *fixture, tr *optimization176SchedulerTrace) *finance.Service {
	t.Helper()
	config := f.api.DB.Config().Copy()
	config.ConnConfig.Tracer = tr
	db, err := pgxpool.NewWithConfig(context.Background(), config)
	if err != nil {
		t.Fatal("cannot open fixture-only traced scheduler pool", err)
	}
	t.Cleanup(db.Close)
	return &finance.Service{DB: db}
}

func optimization176SchedulerDay(t *testing.T, f *fixture, zone string) string {
	t.Helper()
	var today string
	if err := f.owner.QueryRow(context.Background(), "SELECT (clock_timestamp() AT TIME ZONE $1)::date::text", zone).Scan(&today); err != nil {
		t.Fatal("cannot observe actual database day", err)
	}
	return today
}

func optimization176SubscriptionBase(s finance.Subscription) finance.Base {
	return finance.Base{ExpectedVersion: s.Version, RevisionID: s.CurrentRevisionID, ContentHash: s.ContentHash, Reason: "exact synthetic scheduler configuration"}
}

func optimization176SubscriptionTransition(t *testing.T, f *fixture, sub finance.Subscription, action string) finance.Subscription {
	t.Helper()
	r, v := f.with(t).request("POST", "/v1/subscriptions/"+sub.ID+"/transition", f.aliceToken, core.NewID(), finance.SubscriptionTransition{Base: optimization176SubscriptionBase(sub), Action: action, VendorEvidenceVersionIDs: []string{}}, nil)
	expect(t, r, 200, v)
	return data[finance.Subscription](t, v)
}

func optimization176SubscriptionFixture(t *testing.T, f *fixture, zone string, offset int, evidence string) finance.Subscription {
	t.Helper()
	ctx := context.Background()
	for _, key := range []string{"subscription_manager", "party_manager"} {
		if _, err := f.owner.Exec(ctx, `INSERT INTO role_bindings(id,org_id,user_id,role_id,scope_type,classification_ceiling) SELECT $1,$2,$3,id,'org','project_restricted' FROM roles WHERE org_id=$2 AND key=$4`, core.NewID(), f.org, f.alice, key); err != nil {
			t.Fatal("cannot bind isolated scheduler roles", err)
		}
	}
	f.aliceToken = memberMFAToken(f, "alice", "android")
	var projectID *string
	classification := "internal"
	if evidence != "" {
		if err := f.owner.QueryRow(ctx, "SELECT d.project_id,f.classification FROM file_versions v JOIN files f ON f.org_id=v.org_id AND f.id=v.file_id JOIN folders d ON d.org_id=f.org_id AND d.id=f.folder_id WHERE v.org_id=$1 AND v.id=$2", f.org, evidence).Scan(&projectID, &classification); err != nil {
			t.Fatal("cannot retain legal archive evidence scope", err)
		}
	}
	r, v := f.with(t).request("POST", "/v1/parties", f.aliceToken, core.NewID(), party.Create{Content: party.Content{Name: "Synthetic projection supplier", Kind: "organization", Relationships: []string{"supplier"}}, Classification: "internal", Reason: "isolated candidate projection"}, nil)
	expect(t, r, 201, v)
	supplier := data[party.Party](t, v)
	today := optimization176SchedulerDay(t, f, zone)
	date, err := time.Parse(time.DateOnly, today)
	if err != nil {
		t.Fatal(err)
	}
	first, one, cycle := date.AddDate(0, 0, offset).Format(time.DateOnly), 1, "custom"
	content := finance.SubscriptionContent{Product: "Synthetic projection subscription", Supplier: &finance.PartyRef{PartyID: supplier.ID, RevisionID: supplier.CurrentRevisionID}, OwnerID: &f.alice, Category: "scheduler176", StartDate: &first, FirstChargeDate: &first, Cycle: &cycle, CustomIntervalDays: &one, Timezone: zone, RenewalMode: "manual", VendorState: "unknown", ReminderDays: []int{}, VendorEvidenceVersionIDs: []string{}, Prices: []finance.SubscriptionPriceInput{{EffectiveFrom: first, Currency: "HKD", Amount: "1", Plan: "Synthetic daily plan"}}}
	if evidence != "" {
		var now time.Time
		if err = f.owner.QueryRow(ctx, "SELECT clock_timestamp()").Scan(&now); err != nil {
			t.Fatal(err)
		}
		checked := now.Add(-time.Second).UTC().Format(time.RFC3339Nano)
		content.VendorState, content.VendorCheckedAt, content.VendorEvidenceVersionIDs = "cancelled", &checked, []string{evidence}
	}
	r, v = f.with(t).request("POST", "/v1/subscriptions", f.aliceToken, core.NewID(), finance.SubscriptionCreate{SubscriptionContent: content, SourceKey: "synthetic:" + core.NewID(), ProjectID: projectID, Classification: classification, Reason: "legal scheduler candidate fixture"}, nil)
	expect(t, r, 201, v)
	return optimization176SubscriptionTransition(t, f, data[finance.Subscription](t, v), "activate")
}

// Head/fixed business facts exclude the expected skip audit/outbox and job ack.
// No forecast, reminder, money, head version or lifecycle event may be produced.
func optimization176SchedulerBusinessFacts(t *testing.T, f *fixture, id string) [9]int64 {
	t.Helper()
	var facts [9]int64
	err := f.owner.QueryRow(context.Background(), `SELECT s.version,
		(SELECT count(*) FROM subscription_periods WHERE org_id=s.org_id AND subscription_id=s.id),
		(SELECT count(*) FROM subscription_period_revisions WHERE org_id=s.org_id),
		(SELECT count(*) FROM subscription_reminders WHERE org_id=s.org_id),
		(SELECT count(*) FROM actual_cost_entries WHERE org_id=s.org_id),
		(SELECT count(*) FROM payment_records WHERE org_id=s.org_id),
		(SELECT count(*) FROM subscription_events WHERE org_id=s.org_id AND subscription_id=s.id),
		(SELECT count(*) FROM subscription_prices WHERE org_id=s.org_id),
		(SELECT count(*) FROM outbox_events WHERE org_id=s.org_id AND event_type='subscription.reminder.due')
		FROM subscriptions s WHERE s.org_id=$1 AND s.id=$2`, f.org, id).Scan(&facts[0], &facts[1], &facts[2], &facts[3], &facts[4], &facts[5], &facts[6], &facts[7], &facts[8])
	if err != nil {
		t.Fatal("cannot read business facts", err)
	}
	return facts
}

func optimization176ClaimSubscription(t *testing.T, f *fixture) jobqueue.Job {
	t.Helper()
	j, err := (jobqueue.Queue{DB: f.api.DB}).Claim(context.Background(), []string{"subscription.generate.v1"}, "finance", "scheduler176."+core.NewID(), 2*time.Minute)
	if err != nil || j == nil {
		t.Fatal("cannot claim isolated subscription job", err)
	}
	return *j
}

func TestOptimization176SubscriptionSchedulerStaleCandidates(t *testing.T) {
	for _, scenario := range []string{"config_revision", "pause", "resume_new_control", "archive", "restore_new_control"} {
		t.Run(scenario, func(t *testing.T) {
			ctx := context.Background()
			var f *fixture
			evidence := ""
			if scenario == "archive" || scenario == "restore_new_control" {
				u, file, _, _, _ := restorationFixture(t, 15)
				f, evidence = u.f, file.Version.ID
			} else {
				f = setup(t)
			}
			sub := optimization176SubscriptionFixture(t, f, optimization176SchedulerZones[0], -1, evidence)
			if evidence != "" {
				// Cancel/verify/archive are ordinary legal commands; archive needs
				// immutable file proof and no unreconciled periods. Never bypass it.
				sub = optimization176SubscriptionTransition(t, f, sub, "cancel")
			}
			original, current := sub, sub
			day := optimization176SchedulerDay(t, f, sub.Timezone)
			var oldControl int64
			if err := f.owner.QueryRow(ctx, `SELECT max(subscription_version) FROM subscription_events WHERE org_id=$1 AND subscription_id=$2 AND kind IN ('activated','resumed','restored')`, f.org, sub.ID).Scan(&oldControl); err != nil {
				t.Fatal(err)
			}
			tr := &optimization176SchedulerTrace{}
			tr.afterProjection = func() {
				switch scenario {
				case "config_revision":
					content := current.SubscriptionContent
					content.Notes = "new immutable configuration after first candidate projection"
					r, v := f.with(t).request("PATCH", "/v1/subscriptions/"+sub.ID, f.aliceToken, core.NewID(), finance.SubscriptionPatch{SubscriptionContent: content, Base: optimization176SubscriptionBase(current)}, nil)
					expect(t, r, 200, v)
					current = data[finance.Subscription](t, v)
				case "pause", "resume_new_control":
					current = optimization176SubscriptionTransition(t, f, current, "pause")
					if scenario == "resume_new_control" {
						current = optimization176SubscriptionTransition(t, f, current, "resume")
					}
				case "archive", "restore_new_control":
					current = optimization176SubscriptionTransition(t, f, current, "archive")
					if scenario == "restore_new_control" {
						current = optimization176SubscriptionTransition(t, f, current, "restore")
					}
				}
			}
			service := optimization176TracedScheduler(t, f, tr)
			out, err := service.ScheduleSubscriptions(ctx)
			if err != nil || !tr.fired || tr.projections != 1 || tr.clocks != 1 || out.Enqueued != 2 || out.LimitReached || tr.begins != 2 || tr.commits != 2 || tr.rollbacks != 0 {
				t.Fatal("stale candidate must retain both fixed windows and per-job commits", out, tr, err)
			}
			var invalid int
			if err = f.owner.QueryRow(ctx, `SELECT count(*) FROM jobs WHERE org_id=$1 AND kind='subscription.generate.v1' AND
				(payload->>'subscription_id' IS DISTINCT FROM $2 OR payload->>'configuration_revision_id' IS DISTINCT FROM $3
				OR payload->>'configuration_hash' IS DISTINCT FROM $4 OR payload->>'control_version' IS DISTINCT FROM $5
				OR payload->>'business_date' IS DISTINCT FROM $6)`, f.org, original.ID, original.CurrentRevisionID, original.ContentHash, fmt.Sprint(oldControl), day).Scan(&invalid); err != nil || invalid != 0 {
				t.Fatal("enqueue replaced the projected fixed input", invalid, err)
			}
			facts := optimization176SchedulerBusinessFacts(t, f, sub.ID)
			for n := 0; n < 2; n++ {
				j := optimization176ClaimSubscription(t, f)
				forged := j
				forged.FencingToken++
				if _, err = service.ProcessSubscriptionJob(ctx, forged); core.PublicError(err).Code != "JOB_LEASE_LOST" || optimization176SchedulerBusinessFacts(t, f, sub.ID) != facts {
					t.Fatal("forged fence changed business facts", err)
				}
				result, e := service.ProcessSubscriptionJob(ctx, j)
				if e != nil || !result.Skipped || result.Generated != nil || result.RemindersQueued != 0 || result.ReminderLimitReached || optimization176SchedulerBusinessFacts(t, f, sub.ID) != facts {
					t.Fatal("superseded candidate generated business effects", result, e)
				}
				var state string
				var audits, events int
				if e = f.owner.QueryRow(ctx, `SELECT state,(SELECT count(*) FROM audit_events WHERE job_id=j.id AND action='subscription.generation.skipped'),(SELECT count(*) FROM outbox_events WHERE request_id='job/'||j.id::text AND event_type='subscription.generation.skipped') FROM jobs j WHERE id=$1`, j.ID).Scan(&state, &audits, &events); e != nil || state != "succeeded" || audits != 1 || events != 1 {
					t.Fatal("stale job lacks atomic skip receipt", state, audits, events, e)
				}
			}
			want := 2
			if scenario == "pause" || scenario == "archive" {
				want = 0
			}
			out, err = service.ScheduleSubscriptions(ctx)
			if err != nil || out.Enqueued != want || out.LimitReached {
				t.Fatal("next scheduler did not observe current state/revision/control", out, err)
			}
			if want > 0 {
				var control int64
				if err = f.owner.QueryRow(ctx, `SELECT max(subscription_version) FROM subscription_events WHERE org_id=$1 AND subscription_id=$2 AND kind IN ('activated','resumed','restored')`, f.org, sub.ID).Scan(&control); err != nil {
					t.Fatal(err)
				}
				if scenario != "config_revision" && control <= oldControl {
					t.Fatal("legal resume/restore failed to advance control")
				}
				if err = f.owner.QueryRow(ctx, `SELECT count(*) FROM jobs WHERE org_id=$1 AND kind='subscription.generate.v1' AND state='queued' AND
					(payload->>'configuration_revision_id' IS DISTINCT FROM $2 OR payload->>'configuration_hash' IS DISTINCT FROM $3 OR payload->>'control_version' IS DISTINCT FROM $4)`, f.org, current.CurrentRevisionID, current.ContentHash, fmt.Sprint(control)).Scan(&invalid); err != nil || invalid != 0 {
					t.Fatal("fresh jobs failed current revision/control oracle", invalid, err)
				}
			}
			again, err := service.ScheduleSubscriptions(ctx)
			if err != nil || again.Enqueued != 0 || again.LimitReached || optimization176SchedulerBusinessFacts(t, f, sub.ID) != facts || optimization176SchedulerDay(t, f, sub.Timezone) != day {
				t.Fatal("repeat scheduling duplicated or local day crossed", again, err)
			}
		})
	}
}

func TestOptimization176SubscriptionSchedulerWindows(t *testing.T) {
	t.Run("fixed clock windows and immutable dedup", func(t *testing.T) {
		f := setup(t)
		ctx := context.Background()
		sub := optimization176SubscriptionFixture(t, f, optimization176SchedulerZones[1], -1, "")
		day := optimization176SchedulerDay(t, f, sub.Timezone)
		date, _ := time.Parse(time.DateOnly, day)
		tr := &optimization176SchedulerTrace{}
		service := optimization176TracedScheduler(t, f, tr)
		out, err := service.ScheduleSubscriptions(ctx)
		if err != nil || out.Enqueued != 2 || out.LimitReached || tr.projections != 1 || tr.clocks != 1 || tr.begins != 2 || tr.commits != 2 || tr.rollbacks != 0 {
			t.Fatal("one item must read one clock and commit each window independently", out, tr, err)
		}
		rows, err := f.owner.Query(ctx, "SELECT dedup_key,payload FROM jobs WHERE org_id=$1 AND kind='subscription.generate.v1' ORDER BY payload->>'window'", f.org)
		if err != nil {
			t.Fatal(err)
		}
		var keys []string
		var payloads [][]byte
		for rows.Next() {
			var key string
			var raw []byte
			if err = rows.Scan(&key, &raw); err != nil {
				rows.Close()
				t.Fatal(err)
			}
			var in finance.SubscriptionGenerationJob
			if err = json.Unmarshal(raw, &in); err != nil || in.SubscriptionID != sub.ID || in.ConfigurationRevisionID != sub.CurrentRevisionID || in.ConfigurationHash != sub.ContentHash || in.ControlVersion != 2 || in.BusinessDate != day || key != fmt.Sprintf("subscription/%s/%s/2/%s/%s", sub.ID, sub.CurrentRevisionID, day, in.Window) {
				rows.Close()
				t.Fatal("scheduler fixed input differs from its candidate", in, err)
			}
			wantFrom, wantTo := day, date.AddDate(0, 0, 366).Format(time.DateOnly)
			if in.Window == "catchup" {
				wantFrom, wantTo = *sub.FirstChargeDate, day
			} else if in.Window != "forward" {
				rows.Close()
				t.Fatal("unexpected scheduler window", in.Window)
			}
			if in.From != wantFrom || in.To != wantTo {
				rows.Close()
				t.Fatal("forward/catchup boundary shifted", in)
			}
			keys, payloads = append(keys, key), append(payloads, raw)
		}
		err = rows.Err()
		rows.Close()
		if err != nil || len(keys) != 2 {
			t.Fatal("missing fixed windows", len(keys), err)
		}
		queue := jobqueue.Queue{DB: f.api.DB}
		tx, err := f.api.DB.Begin(ctx)
		if err != nil {
			t.Fatal(err)
		}
		defer tx.Rollback(ctx)
		input := jobqueue.Input{OrgID: f.org, Kind: "subscription.generate.v1", Lane: "finance", DedupKey: keys[0], PayloadVersion: 1, Payload: payloads[0], MaxAttempts: 8}
		if _, inserted, e := queue.Enqueue(ctx, tx, input); e != nil || inserted {
			t.Fatal("identical fixed job did not dedup safely", inserted, e)
		}
		if err = tx.Commit(ctx); err != nil {
			t.Fatal(err)
		}
		var changed finance.SubscriptionGenerationJob
		if err = json.Unmarshal(input.Payload, &changed); err != nil {
			t.Fatal(err)
		}
		changed.ControlVersion++
		input.Payload, err = json.Marshal(changed)
		if err != nil {
			t.Fatal(err)
		}
		tx, err = f.api.DB.Begin(ctx)
		if err != nil {
			t.Fatal(err)
		}
		defer tx.Rollback(ctx)
		_, inserted, err := queue.Enqueue(ctx, tx, input)
		if core.PublicError(err).Code != "JOB_DEDUP_MISMATCH" || inserted {
			t.Fatal("same dedup key accepted changed fixed control", inserted, err)
		}
		if err = tx.Rollback(ctx); err != nil {
			t.Fatal(err)
		}
		again, err := service.ScheduleSubscriptions(ctx)
		var count int
		if e := f.owner.QueryRow(ctx, "SELECT count(*) FROM jobs WHERE org_id=$1 AND kind='subscription.generate.v1'", f.org).Scan(&count); e != nil || count != 2 || err != nil || again.Enqueued != 0 || tr.clocks != 1 || optimization176SchedulerDay(t, f, sub.Timezone) != day {
			t.Fatal("dedup changed jobs or a later item clock was added", count, again, err, e)
		}
	})
	t.Run("failed later enqueue rolls back only its own transaction", func(t *testing.T) {
		f := setup(t)
		ctx := context.Background()
		sub := optimization176SubscriptionFixture(t, f, optimization176SchedulerZones[0], -1, "")
		day := optimization176SchedulerDay(t, f, sub.Timezone)
		// Add a failing trigger without removing or disabling any existing guard.
		failureSQL := "CREATE FUNCTION optimization176_fail_catchup() RETURNS trigger LANGUAGE plpgsql AS $$ BEGIN IF NEW.kind='subscription.generate.v1' AND NEW.payload->>'window'='catchup' THEN RAISE EXCEPTION 'isolated catchup enqueue failure'; END IF; RETURN NEW; END $$; CREATE TRIGGER optimization176_fail_catchup BEFORE INSERT ON jobs FOR EACH ROW EXECUTE FUNCTION optimization176_fail_catchup()"
		cleanupSQL := "DROP TRIGGER IF EXISTS optimization176_fail_catchup ON jobs; DROP FUNCTION IF EXISTS optimization176_fail_catchup()"
		if _, err := f.owner.Exec(ctx, failureSQL); err != nil {
			t.Fatal(err)
		}
		defer f.owner.Exec(ctx, cleanupSQL)
		tr := &optimization176SchedulerTrace{}
		service := optimization176TracedScheduler(t, f, tr)
		facts := optimization176SchedulerBusinessFacts(t, f, sub.ID)
		out, err := service.ScheduleSubscriptions(ctx)
		if err == nil || out.Enqueued != 1 || out.LimitReached || tr.clocks != 1 || tr.begins != 2 || tr.commits != 1 || tr.rollbacks != 1 || optimization176SchedulerBusinessFacts(t, f, sub.ID) != facts {
			t.Fatal("per-job failure lost earlier commit or escaped rollback", out, tr, err)
		}
		var jobs, forward, catchup int
		if err = f.owner.QueryRow(ctx, "SELECT count(*),count(*) FILTER(WHERE payload->>'window'='forward'),count(*) FILTER(WHERE payload->>'window'='catchup') FROM jobs WHERE org_id=$1 AND kind='subscription.generate.v1'", f.org).Scan(&jobs, &forward, &catchup); err != nil || jobs != 1 || forward != 1 || catchup != 0 {
			t.Fatal("failed transaction left the wrong queue rows", jobs, forward, catchup, err)
		}
		if _, err = f.owner.Exec(ctx, cleanupSQL); err != nil {
			t.Fatal(err)
		}
		out, err = service.ScheduleSubscriptions(ctx)
		if err != nil || out.Enqueued != 1 || out.LimitReached || optimization176SchedulerBusinessFacts(t, f, sub.ID) != facts {
			t.Fatal("next call did not fill only the rolled-back window", out, err)
		}
		out, err = service.ScheduleSubscriptions(ctx)
		if err != nil || out.Enqueued != 0 || out.LimitReached || optimization176SchedulerDay(t, f, sub.Timezone) != day {
			t.Fatal("rollback repair duplicated fixed jobs or crossed local midnight", out, err)
		}
	})
}
