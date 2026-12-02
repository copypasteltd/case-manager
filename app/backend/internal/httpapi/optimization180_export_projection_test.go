package httpapi

import (
	"bytes"
	"context"
	"encoding/json"
	"net/url"
	"testing"
	"time"

	"copypaste.hk/platform/internal/core"
	"copypaste.hk/platform/internal/finance"
	"copypaste.hk/platform/internal/jobqueue"
	"copypaste.hk/platform/internal/party"
	"copypaste.hk/platform/internal/platform"
)

// Execute the unchanged 101-export fixture, independent oracles and 12 records.
// Its original MEASUREMENT179 producer/file is intentional; execution is 180.
func TestOptimization180ReportExportProjectionBaseline(t *testing.T) {
	TestOptimization179ReportExportListBaseline(t)
}

func TestOptimization180ReportExportProjectionStates(t *testing.T) {
	u, formal, _, _, _ := restorationFixture(t, 15)
	f, ctx := u.f, context.Background()
	check := func(ok bool, invariant string) {
		t.Helper()
		if !ok {
			t.Fatal("measurement180 export state invariant: " + invariant)
		}
	}
	exec := func(sql string, args ...any) {
		t.Helper()
		_, err := f.owner.Exec(ctx, sql, args...)
		check(err == nil, "isolated fixture command") // Never log SQL or raw errors.
	}
	for _, role := range []string{"finance_reporter", "finance_exporter", "party_manager", "cost_recorder", "cost_confirmer"} {
		exec("INSERT INTO role_bindings(id,org_id,user_id,role_id,scope_type,classification_ceiling) SELECT gen_random_uuid(),$1,$2,id,'org','project_restricted' FROM roles WHERE org_id=$1 AND key=$3", f.org, f.alice, role)
	}
	exec("INSERT INTO role_bindings(id,org_id,user_id,role_id,scope_type,classification_ceiling) SELECT gen_random_uuid(),$1,$2,id,'org','project_restricted' FROM roles WHERE org_id=$1 AND key IN ('finance_reporter','finance_exporter')", f.org, f.bob)
	f.aliceToken = memberMFAToken(f, "alice", "android")
	f.bobToken = f.login("bob", "android").AccessToken
	_, err := f.api.Identity.Authenticate(ctx, f.aliceToken)
	check(err == nil, "current ordinary actor")
	post := func(path string, input any, status int) response {
		t.Helper()
		r, v := f.request("POST", path, f.aliceToken, core.NewID(), input, nil)
		check(r.Code == status && v.Error == nil, "ordinary command")
		return v
	}
	get := func(path, token string, status int) response {
		t.Helper()
		r, v := f.request("GET", path, token, "", nil, nil)
		check(r.Code == status && (status != 200 || v.Error == nil), "ordinary read")
		return v
	}
	list := func(state, cursor, token string, limit int) core.Page[finance.ReportExport] {
		t.Helper()
		q := url.Values{"kind": {"incurred"}, "state": {state}, "limit": {"20"}}
		if limit == 1 {
			q.Set("limit", "1")
		}
		if cursor != "" {
			q.Set("cursor", cursor)
		}
		return data[core.Page[finance.ReportExport]](t, get("/v1/finance/report-exports?"+q.Encode(), token, 200))
	}
	detail := func(id string) finance.ReportExport {
		t.Helper()
		return data[finance.ReportExport](t, get("/v1/finance/report-exports/"+id, f.aliceToken, 200))
	}
	equal := func(a, b finance.ReportExport) bool {
		left, e1 := json.Marshal(a)
		right, e2 := json.Marshal(b)
		return e1 == nil && e2 == nil && bytes.Equal(left, right) // All 14 fields/nulls.
	}
	cleared := func(e finance.ReportExport) bool {
		return e.AsOf == nil && e.RowCount == nil && e.CSVBytes == nil && e.CSVSHA256 == nil
	}
	pid := *formal.File.ProjectID
	supplier := data[party.Party](t, post("/v1/parties", party.Create{Content: party.Content{Name: "Synthetic projection supplier", Kind: "organization", Relationships: []string{"supplier"}}, ProjectID: &pid, Classification: "project_restricted", Reason: "isolated ordinary state source"}, 201))
	date, currency, amount := "2025-01-01", "HKD", "10"
	cost := data[finance.Cost](t, post("/v1/costs", finance.Create{Content: finance.Content{Title: "Synthetic projection source", OccurredOn: &date, Currency: &currency, Amount: &amount, Category: "software", Counterparty: &finance.PartyRef{PartyID: supplier.ID, RevisionID: supplier.CurrentRevisionID}, Allocations: []finance.Allocation{{ProjectID: &pid, Amount: "10"}}, EvidenceVersionIDs: []string{formal.Version.ID}}, SourceKey: "manual:" + core.NewID(), ProjectID: &pid, Classification: "project_restricted", Reason: "ordinary minimal state source"}, 201))
	post("/v1/costs/"+cost.ID+"/confirm", finance.Base{ExpectedVersion: cost.Version, RevisionID: cost.CurrentRevisionID, ContentHash: cost.ContentHash, Reason: "fixed ordinary source"}, 200)
	filters := finance.ReportQuery{Kind: "incurred", From: "2025-01-01", To: "2025-02-01", Currency: "HKD", ProjectID: &pid}
	create := func() finance.ReportExport {
		t.Helper()
		return data[finance.ReportExport](t, post("/v1/finance/report-exports", finance.ReportExportCreate{Filters: filters, Reason: "bounded ordinary state fixture"}, 202))
	}
	service := &finance.Service{DB: f.api.DB, Commands: platform.Commands{DB: f.api.DB}, Pager: platform.Pager{Key: f.api.Config.CursorKey}}
	queue := jobqueue.Queue{DB: f.api.DB}
	process := func(record finance.ReportExport) {
		t.Helper()
		job, claimErr := queue.Claim(ctx, []string{finance.ReportExportKind}, "reports", "optimization180-states", 2*time.Minute)
		check(claimErr == nil && job != nil && job.ID == record.JobID, "exact ordinary worker claim")
		check(service.ProcessReportExport(ctx, *job) == nil, "normal worker before expiry")
	}
	ready := create()
	process(ready)
	ready = detail(ready.ID)
	page := list("succeeded", "", f.aliceToken, 20)
	check(len(page.Items) == 1 && equal(page.Items[0], ready) && ready.State == "succeeded" && ready.Attempt == 1 && ready.ErrorCode == nil && ready.CanDownload && !ready.CanCancel && ready.RowCount != nil && *ready.RowCount == 1 && ready.CSVBytes != nil && *ready.CSVBytes > 0 && ready.CSVSHA256 != nil && ready.AsOf != nil, "succeeded detail equality")
	cancelled := create()
	cancelled = data[finance.ReportExport](t, post("/v1/finance/report-exports/"+cancelled.ID+"/cancel", map[string]string{"reason": "ordinary cancellation state"}, 200))
	page = list("cancelled", "", f.aliceToken, 20)
	check(len(page.Items) == 1 && equal(page.Items[0], detail(cancelled.ID)) && cancelled.State == "cancelled" && !cancelled.CanCancel && !cancelled.CanDownload && cleared(cancelled), "ordinary cancelled metadata")
	// The only queued job now is a legal pending API request used as the fixed
	// authority/filter basis. Cancel it before claiming the short-lived clone.
	basis := create()
	post("/v1/finance/report-exports/"+basis.ID+"/cancel", map[string]string{"reason": "use separately guarded expiry basis"}, 200)
	insert := func(past bool) finance.ReportExport {
		t.Helper()
		id := core.NewID()
		tx, beginErr := f.owner.Begin(ctx)
		check(beginErr == nil, "expiry basis transaction")
		defer tx.Rollback(ctx)
		payload, _ := json.Marshal(map[string]string{"export_id": id})
		jobID, inserted, enqueueErr := queue.Enqueue(ctx, tx, jobqueue.Input{OrgID: f.org, Kind: finance.ReportExportKind, Lane: "reports", DedupKey: "finance-report-export/" + id, PayloadVersion: 1, Payload: payload, MaxAttempts: 4})
		check(enqueueErr == nil && inserted, "exact guarded expiry job")
		// Times are chosen at INSERT, never rewritten. Both intervals satisfy
		// the original retention CHECK; every immutable/snapshot guard stays on.
		created, expires := "clock_timestamp()", "clock_timestamp()+interval '5 seconds'"
		if past {
			created, expires = "clock_timestamp()-interval '25 hours'", "clock_timestamp()-interval '1 hour'"
		}
		tag, insertErr := tx.Exec(ctx, "INSERT INTO finance_report_exports(id,org_id,requester_id,channel,auth_version,authorization_version,filters,job_id,reason,created_at,expires_at) SELECT $1,org_id,requester_id,channel,auth_version,authorization_version,filters,$2,reason,"+created+","+expires+" FROM finance_report_exports WHERE org_id=$3 AND id=$4", id, jobID, f.org, basis.ID)
		check(insertErr == nil && tag.RowsAffected() == 1 && tx.Commit(ctx) == nil, "immutable legal expiry insert")
		return finance.ReportExport{ID: id, JobID: jobID}
	}
	short := insert(false)
	process(short)
	short = detail(short.ID)
	check(short.State == "succeeded" && short.CanDownload && short.RowCount != nil && *short.RowCount == 1 && short.CSVSHA256 != nil, "short snapshot succeeded within five seconds")
	past := insert(true) // Expired queued/no-snapshot row is never sent to a worker.
	queued := create()
	page = list("queued", "", f.aliceToken, 20)
	var snapshots int
	check(f.owner.QueryRow(ctx, "SELECT count(*) FROM finance_report_snapshots WHERE org_id=$1 AND export_id=$2", f.org, queued.ID).Scan(&snapshots) == nil && snapshots == 0, "queued snapshot absent")
	check(len(page.Items) == 1 && equal(page.Items[0], detail(queued.ID)) && page.Items[0].State == "queued" && page.Items[0].Attempt == 0 && page.Items[0].CanCancel && !page.Items[0].CanDownload && cleared(page.Items[0]), "queued no snapshot")
	// Wait only after observed successful snapshot publication. PostgreSQL is
	// the expiry authority; a bounded wait never changes production clocks.
	waitCtx, stop := context.WithTimeout(ctx, 8*time.Second)
	defer stop()
	_, err = f.owner.Exec(waitCtx, "SELECT pg_sleep(GREATEST(0,EXTRACT(EPOCH FROM (expires_at-clock_timestamp())))+0.05) FROM finance_report_exports WHERE org_id=$1 AND id=$2", f.org, short.ID)
	check(err == nil, "bounded database expiry wait")
	var expired bool
	check(f.owner.QueryRow(ctx, "SELECT expires_at<=clock_timestamp() FROM finance_report_exports WHERE org_id=$1 AND id=$2", f.org, short.ID).Scan(&expired) == nil && expired, "database expiry crossed")
	var sourceRoles []string
	check(f.owner.QueryRow(ctx, "SELECT array_agg(role_id::text) FROM role_actions WHERE org_id=$1 AND action='cost.read'", f.org).Scan(&sourceRoles) == nil && len(sourceRoles) > 0, "source read role basis")
	exec("DELETE FROM role_actions WHERE org_id=$1 AND action='cost.read'", f.org)
	defer func() {
		for _, id := range sourceRoles {
			exec("INSERT INTO role_actions(org_id,role_id,action) VALUES($1,$2,'cost.read') ON CONFLICT DO NOTHING", f.org, id)
		}
	}()
	page = list("expired", "", f.aliceToken, 20)
	check(len(page.Items) == 2 && page.NextCursor == nil, "expired visible after source loss")
	expected := short
	expected.State, expected.AsOf, expected.RowCount, expected.CSVBytes, expected.CSVSHA256, expected.CanCancel, expected.CanDownload = "expired", nil, nil, nil, nil, false, false
	check(equal(page.Items[0], expected) && page.Items[1].ID == past.ID && page.Items[1].State == "expired" && cleared(page.Items[1]) && !page.Items[1].CanCancel && !page.Items[1].CanDownload && page.Items[1].Attempt == 0, "expired known metadata cleared")
	// Do not require detail equality after source withdrawal: the original
	// owner/source checks are separate from the list's expired-source exception.
	// The known successful metadata above supplies the explicit expired oracle.
	page = list("succeeded", "", f.aliceToken, 20)
	check(len(page.Items) == 0 && page.NextCursor == nil, "unexpired succeeded hidden after source loss")
	check(f.owner.QueryRow(ctx, "SELECT count(*) FROM finance_report_snapshots s JOIN finance_report_exports e ON e.org_id=s.org_id AND e.id=s.export_id WHERE e.org_id=$1 AND e.id=$2 AND e.expires_at>clock_timestamp()", f.org, ready.ID).Scan(&snapshots) == nil && snapshots == 1, "hidden snapshot still unexpired")
	page = list("expired", "", f.bobToken, 20)
	check(len(page.Items) == 0 && page.NextCursor == nil, "other authorized exporter isolated")
	first := list("expired", "", f.aliceToken, 1)
	check(len(first.Items) == 1 && first.Items[0].ID == short.ID && first.NextCursor != nil, "expired first page")
	second := list("expired", *first.NextCursor, f.aliceToken, 1)
	check(len(second.Items) == 1 && second.Items[0].ID == past.ID && second.NextCursor == nil, "expired next page order")
	for _, changed := range []string{"kind=incurred&state=succeeded", "kind=cash&state=expired", "state=expired"} {
		v := get("/v1/finance/report-exports?"+changed+"&limit=1&cursor="+url.QueryEscape(*first.NextCursor), f.aliceToken, 400)
		check(v.Error != nil && v.Error.Code == "INVALID_CURSOR", "cursor bound to filters")
	}
	v := get("/v1/finance/report-exports?kind=incurred&state=expired&limit=1&cursor="+url.QueryEscape(*first.NextCursor), f.bobToken, 400)
	check(v.Error != nil && v.Error.Code == "INVALID_CURSOR", "cursor bound to owner")
	t.Log(`MEASUREMENT180 {"kind":"report_export_states","queued_no_snapshot":true,"succeeded_detail_equal":true,"expired_visible_after_source_loss":true,"expired_metadata_cleared":true,"unexpired_hidden_after_source_loss":true,"owner_isolated":true,"cursor_filters_bound":true}`)
}
