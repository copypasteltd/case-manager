package httpapi

import (
	"bytes"
	"context"
	"encoding/csv"
	"encoding/json"
	"net/http/httptest"
	"net/url"
	"strconv"
	"strings"
	"testing"
	"time"

	"copypaste.hk/platform/internal/core"
	"copypaste.hk/platform/internal/finance"
	"copypaste.hk/platform/internal/jobqueue"
	"copypaste.hk/platform/internal/party"
	"copypaste.hk/platform/internal/platform"
)

// This fixture uses the isolated native PostgreSQL harness and the actual HTTP
// handlers/worker. It never needs a browser, an external account or a daemon.
func TestFinancialReportKindsLifecycleAndAuthority(t *testing.T) {
	u, formal, _, _, _ := restorationFixture(t, 15)
	f, ctx := u.f, context.Background()
	pid := *formal.File.ProjectID
	exec := func(query string, args ...any) {
		t.Helper()
		if _, err := f.owner.Exec(ctx, query, args...); err != nil {
			t.Fatal(err)
		}
	}
	for _, user := range []string{f.alice, f.bob} {
		for _, role := range []string{"finance_reporter", "finance_exporter", "cash_reporter", "forecast_reporter"} {
			exec("INSERT INTO role_bindings(id,org_id,user_id,role_id,scope_type,classification_ceiling) SELECT gen_random_uuid(),$1,$2,id,'org','project_restricted' FROM roles WHERE org_id=$1 AND key=$3", f.org, user, role)
		}
	}
	for _, role := range []string{"party_manager", "cost_recorder", "cost_confirmer", "finance_amortization_manager", "payment_recorder", "subscription_manager"} {
		exec("INSERT INTO role_bindings(id,org_id,user_id,role_id,scope_type,classification_ceiling) SELECT gen_random_uuid(),$1,$2,id,'org','project_restricted' FROM roles WHERE org_id=$1 AND key=$3", f.org, f.alice, role)
	}
	exec("INSERT INTO roles(id,org_id,key,name,requires_mfa) VALUES(gen_random_uuid(),$1,'synthetic_report_kind_mfa','Synthetic MFA gate without extra business actions',true)", f.org)
	exec("INSERT INTO role_bindings(id,org_id,user_id,role_id,scope_type,classification_ceiling) SELECT gen_random_uuid(),$1,$2,id,'org','project_restricted' FROM roles WHERE org_id=$1 AND key='synthetic_report_kind_mfa'", f.org, f.bob)
	f.aliceToken = memberMFAToken(f, "alice", "android")
	f.bobToken = memberMFAToken(f, "bob", "android")
	post := func(t *testing.T, path, token string, input any, status int) response {
		t.Helper()
		r, v := f.with(t).request("POST", path, token, core.NewID(), input, nil)
		expect(t, r, status, v)
		return v
	}
	get := func(t *testing.T, path, token string, status int) response {
		t.Helper()
		r, v := f.with(t).request("GET", path, token, "", nil, nil)
		expect(t, r, status, v)
		return v
	}
	download := func(t *testing.T, record finance.ReportExport, token string, status int) []byte {
		t.Helper()
		req := httptest.NewRequest("GET", "/v1/finance/report-exports/"+record.ID+"/download", nil)
		req.Header.Set("Authorization", "Bearer "+token)
		w := httptest.NewRecorder()
		f.handler.ServeHTTP(w, req)
		if w.Code != status {
			t.Fatalf("CSV download status %d, want %d", w.Code, status)
		}
		if status == 200 {
			if record.CSVSHA256 == nil || w.Header().Get("X-Content-SHA256") != *record.CSVSHA256 || core.Digest(w.Body.Bytes()) != *record.CSVSHA256 || w.Header().Get("Cache-Control") != "no-store" || w.Header().Get("Content-Length") != strconv.Itoa(w.Body.Len()) || w.Header().Get("Content-Disposition") != "attachment; filename=\"finance-"+record.Filters.Kind+"-"+record.ID+".csv\"" {
				t.Fatal("CSV identity, hash or private response headers changed")
			}
		}
		return append([]byte(nil), w.Body.Bytes()...)
	}
	ptr := func(v string) *string { return &v }
	base := func(c finance.Cost) finance.Base {
		return finance.Base{ExpectedVersion: c.Version, RevisionID: c.CurrentRevisionID, ContentHash: c.ContentHash, Reason: "synthetic OPT05 exact source"}
	}
	supplier := data[party.Party](t, post(t, "/v1/parties", f.aliceToken, party.Create{Content: party.Content{Name: "Synthetic OPT05 supplier", Kind: "organization", Relationships: []string{"supplier"}}, ProjectID: &pid, Classification: "project_restricted", Reason: "isolated four kind fixture"}, 201))
	cost := data[finance.Cost](t, post(t, "/v1/costs", f.aliceToken, finance.Create{Content: finance.Content{Title: "=Synthetic OPT05 service", OccurredOn: ptr("2025-01-01"), Currency: ptr("HKD"), Amount: ptr("100"), Category: "software", Counterparty: &finance.PartyRef{PartyID: supplier.ID, RevisionID: supplier.CurrentRevisionID}, Allocations: []finance.Allocation{{ProjectID: &pid, Amount: "60"}, {Amount: "40"}}, EvidenceVersionIDs: []string{formal.Version.ID}}, SourceKey: "manual:" + core.NewID(), ProjectID: &pid, Classification: "project_restricted", Reason: "separate original incurred fact"}, 201))
	cost = data[finance.Cost](t, post(t, "/v1/costs/"+cost.ID+"/confirm", f.aliceToken, base(cost), 200))
	planPath := "/v1/costs/" + cost.ID + "/amortization"
	planInput := finance.AmortizationInput{Base: base(cost), ExpectedPlanVersion: 0, Method: "monthly_equal", ServiceFrom: "2025-01-01", ServiceTo: "2025-04-01"}
	preview := data[finance.AmortizationPreview](t, post(t, planPath+"/preview", f.aliceToken, planInput, 200))
	plan := data[finance.AmortizationVersion](t, post(t, planPath, f.aliceToken, finance.AmortizationPublish{AmortizationInput: planInput, PreviewSHA256: preview.ContentSHA256, Acknowledged: true}, 201))
	payment := data[finance.Payment](t, post(t, "/v1/payments", f.aliceToken, finance.PaymentCreate{PaymentContent: finance.PaymentContent{Title: "Synthetic OPT05 cash", Direction: ptr("outgoing"), PaidAt: ptr("2025-01-18T12:00:00+08:00"), Currency: ptr("HKD"), Amount: ptr("90"), Category: "software", Counterparty: &finance.PartyRef{PartyID: supplier.ID, RevisionID: supplier.CurrentRevisionID}, MethodLabel: "synthetic bank fact", ExternalRef: "OPT05-" + core.NewID(), EvidenceVersionIDs: []string{formal.Version.ID}}, SourceKey: "bank:" + core.NewID(), ProjectID: &pid, Classification: "project_restricted", Reason: "cash is not an amortization or settlement"}, 201))
	post(t, "/v1/payments/"+payment.ID+"/record", f.aliceToken, finance.PaymentRecordInput{Base: finance.Base{ExpectedVersion: payment.Version, RevisionID: payment.CurrentRevisionID, ContentHash: payment.ContentHash, Reason: "explicit synthetic cash record"}, RefundAllocations: []finance.RefundAllocation{}}, 200)
	anchor := 31
	sub := data[finance.Subscription](t, post(t, "/v1/subscriptions", f.aliceToken, finance.SubscriptionCreate{SubscriptionContent: finance.SubscriptionContent{Product: "Synthetic OPT05 forecast", Supplier: &finance.PartyRef{PartyID: supplier.ID, RevisionID: supplier.CurrentRevisionID}, OwnerID: &f.alice, Category: "software", StartDate: ptr("2025-01-01"), Cycle: ptr("month"), Timezone: "Asia/Hong_Kong", FirstChargeDate: ptr("2025-01-31"), AnchorDay: &anchor, RenewalMode: "automatic", VendorState: "unknown", ReminderDays: []int{0}, VendorEvidenceVersionIDs: []string{}, Prices: []finance.SubscriptionPriceInput{{EffectiveFrom: "2025-01-01", Currency: "HKD", Amount: "12", Plan: "synthetic fixed monthly price"}}}, SourceKey: "vendor:" + core.NewID(), ProjectID: &pid, Classification: "project_restricted", Reason: "forecast is separate from incurred and cash facts"}, 201))
	subBase := func(s finance.Subscription) finance.Base {
		return finance.Base{ExpectedVersion: s.Version, RevisionID: s.CurrentRevisionID, ContentHash: s.ContentHash, Reason: "explicit synthetic recurring source"}
	}
	sub = data[finance.Subscription](t, post(t, "/v1/subscriptions/"+sub.ID+"/transition", f.aliceToken, finance.SubscriptionTransition{Base: subBase(sub), Action: "activate", VendorEvidenceVersionIDs: []string{}}, 200))
	post(t, "/v1/subscriptions/"+sub.ID+"/periods/generate", f.aliceToken, finance.SubscriptionGenerate{Base: subBase(sub), From: "2025-01-01", To: "2025-04-01"}, 200)
	query := func(kind string) finance.ReportQuery {
		return finance.ReportQuery{Kind: kind, From: "2025-01-01", To: "2025-04-02", Currency: "HKD", Category: "software", Query: "OPT05", SupplierID: &supplier.ID, OwnerID: &f.alice}
	}
	reportPath := func(q finance.ReportQuery) string {
		values := url.Values{"kind": {q.Kind}, "from": {q.From}, "to": {q.To}, "currency": {q.Currency}, "category": {q.Category}, "q": {q.Query}}
		if q.OwnerID != nil {
			values.Set("owner_id", *q.OwnerID)
		}
		if q.SupplierID != nil {
			values.Set("supplier_id", *q.SupplierID)
		}
		if q.ProjectID != nil {
			values.Set("project_id", *q.ProjectID)
		}
		if q.CompanyOnly {
			values.Set("company_only", "true")
		}
		return "/v1/finance/reports?" + values.Encode()
	}
	service := finance.Service{DB: f.api.DB, Commands: platform.Commands{DB: f.api.DB}, Pager: platform.Pager{Key: f.api.Config.CursorKey}}
	queue := jobqueue.Queue{DB: f.api.DB}
	claim := func(t *testing.T, record finance.ReportExport) jobqueue.Job {
		t.Helper()
		job, err := queue.Claim(ctx, []string{finance.ReportExportKind}, "reports", "four-kinds-fixture", 2*time.Minute)
		if err != nil || job == nil || job.ID != record.JobID {
			t.Fatalf("claim exact %s job: %v", record.Filters.Kind, err)
		}
		return *job
	}
	ready := map[string]finance.ReportExport{}
	fixed := map[string][]byte{}
	for _, item := range []struct {
		kind, source string
		rows         int
	}{{"incurred", "cost", 1}, {"cash", "payment", 1}, {"forecast", "subscription_period", 3}, {"amortization", "cost_amortization", 3}} {
		if !t.Run(item.kind+"_create_filter_list_status_and_exact_csv", func(t *testing.T) {
			q := query(item.kind)
			page := data[finance.ReportPage](t, get(t, reportPath(q), f.aliceToken, 200))
			if page.Filters.Kind != item.kind || len(page.Items) != item.rows || page.NextCursor != nil {
				t.Fatalf("filtered %s report does not match complete source count: %+v", item.kind, page)
			}
			for _, row := range page.Items {
				if row.SourceType != item.source || row.OwnerID != f.alice || row.SupplierID == nil || *row.SupplierID != supplier.ID || row.Currency == nil || *row.Currency != "HKD" || row.Category != "software" {
					t.Fatal("report source filters or kind were silently ignored")
				}
			}
			for _, change := range []func(*finance.ReportQuery){func(q *finance.ReportQuery) { q.OwnerID = &f.bob }, func(q *finance.ReportQuery) { q.SupplierID = ptr(core.NewID()) }, func(q *finance.ReportQuery) { q.Currency = "USD" }, func(q *finance.ReportQuery) { q.Category = "not-matching" }, func(q *finance.ReportQuery) { q.Query = "not-matching" }} {
				negative := q
				change(&negative)
				if len(data[finance.ReportPage](t, get(t, reportPath(negative), f.aliceToken, 200)).Items) != 0 {
					t.Fatal("negative report filter did not remove all sources")
				}
			}
			optionsPath := strings.Replace(reportPath(q), "/finance/reports?", "/finance/report-options?", 1)
			for field, expected := range map[string]string{"category": "software", "supplier": supplier.ID, "owner": f.alice} {
				options := data[core.Page[finance.ReportOption]](t, get(t, optionsPath+"&field="+field, f.aliceToken, 200))
				if len(options.Items) != 1 || options.Items[0].Value != expected || options.NextCursor != nil {
					t.Fatalf("%s %s options lost exact matching sources: %+v", item.kind, field, options)
				}
			}
			input := finance.ReportExportCreate{Filters: q, Reason: "isolated four-kind lifecycle"}
			key := core.NewID()
			r, v := f.with(t).request("POST", "/v1/finance/report-exports", f.aliceToken, key, input, nil)
			expect(t, r, 202, v)
			record := data[finance.ReportExport](t, v)
			r, v = f.with(t).request("POST", "/v1/finance/report-exports", f.aliceToken, key, input, nil)
			expect(t, r, 202, v)
			if record.Filters.Kind != item.kind || record.State != "queued" || record.CanDownload || record.CSVSHA256 != nil || data[finance.ReportExport](t, v).ID != record.ID || r.Header().Get("X-Idempotent-Replay") != "true" {
				t.Fatal("creation lost kind, idempotency or honest queued state")
			}
			listPath := "/v1/finance/report-exports?kind=" + item.kind
			listed := data[core.Page[finance.ReportExport]](t, get(t, listPath+"&state=queued", f.aliceToken, 200))
			if len(listed.Items) != 1 || listed.Items[0].ID != record.ID || listed.Items[0].Filters.Kind != item.kind {
				t.Fatal("created export cannot be found by its exact kind and state")
			}
			get(t, "/v1/finance/report-exports/"+record.ID+"/chunks?offset=0&length=1", f.aliceToken, 404)
			job := claim(t, record)
			if err := service.ProcessReportExport(ctx, job); err != nil {
				t.Fatal(err)
			}
			record = data[finance.ReportExport](t, get(t, "/v1/finance/report-exports/"+record.ID, f.aliceToken, 200))
			if record.State != "succeeded" || !record.CanDownload || record.RowCount == nil || *record.RowCount != item.rows {
				t.Fatal("status not reachable after exact worker generation")
			}
			listed = data[core.Page[finance.ReportExport]](t, get(t, listPath+"&state=succeeded", f.aliceToken, 200))
			if len(listed.Items) != 1 || listed.Items[0].ID != record.ID || listed.Items[0].CSVSHA256 == nil || *listed.Items[0].CSVSHA256 != *record.CSVSHA256 {
				t.Fatal("completed export lost current list or immutable hash")
			}
			content := download(t, record, f.aliceToken, 200)
			rows, err := csv.NewReader(bytes.NewReader(bytes.TrimPrefix(content, []byte{0xef, 0xbb, 0xbf}))).ReadAll()
			if err != nil || len(rows) != 7+item.rows {
				t.Fatalf("incomplete %s CSV: rows %d, %v", item.kind, len(rows), err)
			}
			columns, sources := 23, 0
			if item.kind == "amortization" {
				columns = 31
			}
			if len(rows[0]) != columns {
				t.Fatal("legacy CSV shape or amortization evidence columns changed")
			}
			for _, row := range rows[1:] {
				if row[1] != item.kind {
					t.Fatal("CSV mixed report kinds")
				}
				if row[0] == "source" {
					sources++
					if row[2] != item.source {
						t.Fatal("CSV mixed independent source kinds")
					}
					if item.kind == "amortization" && (row[23] != plan.ID || row[24] != "1" || row[25] != plan.ContentSHA256) {
						t.Fatal("CSV lost immutable amortization plan identity")
					}
				}
			}
			if sources != item.rows {
				t.Fatal("CSV truncated its exact source set")
			}
			var chunk struct {
				finance.ReportDownload
				Offset      string `json:"offset"`
				Length      string `json:"length"`
				ChunkSHA256 string `json:"chunk_sha256"`
				Data        []byte `json:"data_base64"`
			}
			v = get(t, "/v1/finance/report-exports/"+record.ID+"/chunks?offset=0&length=17", f.aliceToken, 200)
			if err = json.Unmarshal(v.Data, &chunk); err != nil || len(chunk.Data) != 17 || !bytes.Equal(chunk.Data, content[:17]) || chunk.ID != record.ID || chunk.SHA256 != *record.CSVSHA256 || chunk.Offset != "0" || chunk.Length != "17" || chunk.ChunkSHA256 != core.Digest(chunk.Data) || chunk.Filename != "finance-"+item.kind+"-"+record.ID+".csv" {
				t.Fatal("chunk identity, range or exact hash changed", err)
			}
			ready[item.kind], fixed[item.kind] = record, content
		}) {
			return
		}
	}

	t.Run("invalid_kinds_are_rejected_before_jobs_are_inserted", func(t *testing.T) {
		var before, jobsBefore int
		if err := f.owner.QueryRow(ctx, "SELECT (SELECT count(*) FROM finance_report_exports WHERE org_id=$1),(SELECT count(*) FROM jobs WHERE org_id=$1 AND kind=$2)", f.org, finance.ReportExportKind).Scan(&before, &jobsBefore); err != nil {
			t.Fatal(err)
		}
		for _, kind := range []string{"", "cost", "all", "Amortization", " amortization", "amortization ", "amortisation", "cash,forecast", "amortization\x00", "cash' OR true--"} {
			post(t, "/v1/finance/report-exports", f.aliceToken, finance.ReportExportCreate{Filters: query(kind), Reason: "invalid kinds must not enqueue"}, 422)
			get(t, reportPath(query(kind)), f.aliceToken, 422)
			if kind != "" {
				get(t, "/v1/finance/report-exports?kind="+url.QueryEscape(kind), f.aliceToken, 422)
			}
		}
		for _, suffix := range []string{"kind=amortization&kind=cash", "kind=amortization&state=unknown", "kind=amortization&limit=0", "kind=amortization&project_id=" + pid} {
			get(t, "/v1/finance/report-exports?"+suffix, f.aliceToken, 422)
		}
		var after, jobsAfter int
		if err := f.owner.QueryRow(ctx, "SELECT (SELECT count(*) FROM finance_report_exports WHERE org_id=$1),(SELECT count(*) FROM jobs WHERE org_id=$1 AND kind=$2)", f.org, finance.ReportExportKind).Scan(&after, &jobsAfter); err != nil || before != after || jobsBefore != jobsAfter {
			t.Fatal("invalid kind created an export or job", err)
		}
	})
	t.Run("all_four_kinds_are_owner_only_even_for_another_report_exporter", func(t *testing.T) {
		for _, kind := range []string{"incurred", "cash", "forecast", "amortization"} {
			record := ready[kind]
			page := data[core.Page[finance.ReportExport]](t, get(t, "/v1/finance/report-exports?kind="+kind, f.bobToken, 200))
			if len(page.Items) != 0 || page.NextCursor != nil {
				t.Fatal("kind filter leaked another export owner's history")
			}
			get(t, "/v1/finance/report-exports/"+record.ID, f.bobToken, 404)
			get(t, "/v1/finance/report-exports/"+record.ID+"/chunks?offset=0&length=1", f.bobToken, 404)
			download(t, record, f.bobToken, 404)
			post(t, "/v1/finance/report-exports", "", finance.ReportExportCreate{Filters: query(kind), Reason: "no anonymous export"}, 401)
		}
	})
	t.Run("required_session_mfa_is_not_bypassed_by_report_kind", func(t *testing.T) {
		actor, err := f.api.Identity.Authenticate(ctx, f.aliceToken)
		if err != nil {
			t.Fatal(err)
		}
		exec("UPDATE sessions SET mfa_verified_at=NULL WHERE id=$1", actor.SessionID)
		defer exec("UPDATE sessions SET mfa_verified_at=$2 WHERE id=$1", actor.SessionID, actor.MFAVerifiedAt)
		for _, kind := range []string{"incurred", "cash", "forecast", "amortization"} {
			post(t, "/v1/finance/report-exports", f.aliceToken, finance.ReportExportCreate{Filters: query(kind), Reason: "required MFA must precede export"}, 401)
			get(t, "/v1/finance/report-exports?kind="+kind, f.aliceToken, 401)
			get(t, "/v1/finance/report-exports/"+ready[kind].ID, f.aliceToken, 401)
			get(t, "/v1/finance/report-exports/"+ready[kind].ID+"/chunks?offset=17&length=1", f.aliceToken, 401)
			download(t, ready[kind], f.aliceToken, 401)
		}
	})
	t.Run("amortization_history_cursor_binds_kind_state_owner_and_versions", func(t *testing.T) {
		record := data[finance.ReportExport](t, post(t, "/v1/finance/report-exports", f.aliceToken, finance.ReportExportCreate{Filters: query("amortization"), Reason: "second plan-bound snapshot for real pagination"}, 202))
		job := claim(t, record)
		if err := service.ProcessReportExport(ctx, job); err != nil {
			t.Fatal(err)
		}
		path := "/v1/finance/report-exports?kind=amortization&state=succeeded&limit=1"
		first := data[core.Page[finance.ReportExport]](t, get(t, path, f.aliceToken, 200))
		if len(first.Items) != 1 || first.NextCursor == nil {
			t.Fatal("amortization history did not actually paginate")
		}
		second := data[core.Page[finance.ReportExport]](t, get(t, path+"&cursor="+url.QueryEscape(*first.NextCursor), f.aliceToken, 200))
		if len(second.Items) != 1 || second.Items[0].ID == first.Items[0].ID || second.Items[0].Filters.Kind != "amortization" || second.NextCursor != nil {
			t.Fatal("amortization history duplicated or omitted the second export")
		}
		for _, changed := range []string{"/v1/finance/report-exports?kind=cash&state=succeeded", "/v1/finance/report-exports?kind=amortization&state=queued", "/v1/finance/report-exports?state=succeeded"} {
			get(t, changed+"&cursor="+url.QueryEscape(*first.NextCursor), f.aliceToken, 400)
		}
		get(t, path+"&cursor="+url.QueryEscape(*first.NextCursor), f.bobToken, 400)
		actor, err := f.api.Identity.Authenticate(ctx, f.aliceToken)
		if err != nil {
			t.Fatal(err)
		}
		for _, changed := range []core.Actor{func() core.Actor { a := actor; a.AuthVersion++; return a }(), func() core.Actor { a := actor; a.OrgAuthVersion++; return a }()} {
			if _, err = service.ReportExports(ctx, changed, "amortization", "succeeded", *first.NextCursor, 1); core.PublicError(err).Status != 400 {
				t.Fatal("signed cursor was reused under a new authority version", err)
			}
		}
	})
	t.Run("plan_changes_do_not_rewrite_any_completed_csv_or_relax_recent_mfa", func(t *testing.T) {
		actor, err := f.api.Identity.Authenticate(ctx, f.aliceToken)
		if err != nil {
			t.Fatal(err)
		}
		stop := finance.AmortizationStop{Base: base(cost), ExpectedPlanVersion: plan.Version, Acknowledged: true}
		func() {
			exec("UPDATE sessions SET mfa_verified_at=clock_timestamp()-interval '11 minutes' WHERE id=$1", actor.SessionID)
			defer exec("UPDATE sessions SET mfa_verified_at=$2 WHERE id=$1", actor.SessionID, actor.MFAVerifiedAt)
			post(t, planPath+"/stop", f.aliceToken, stop, 403)
		}()
		post(t, planPath+"/stop", f.aliceToken, stop, 201)
		if len(data[finance.ReportPage](t, get(t, reportPath(query("amortization")), f.aliceToken, 200)).Items) != 0 {
			t.Fatal("stopped plan remains in current amortization view")
		}
		for _, kind := range []string{"incurred", "cash", "forecast", "amortization"} {
			current := data[finance.ReportExport](t, get(t, "/v1/finance/report-exports/"+ready[kind].ID, f.aliceToken, 200))
			if !bytes.Equal(download(t, current, f.aliceToken, 200), fixed[kind]) {
				t.Fatal("a later plan version rewrote completed CSV bytes")
			}
			for _, sql := range []string{"UPDATE finance_report_exports SET reason='rewrite' WHERE id=$1", "UPDATE finance_report_snapshots SET row_count=0 WHERE export_id=$1", "DELETE FROM finance_report_snapshots WHERE export_id=$1"} {
				if _, err := f.api.DB.Exec(ctx, sql, current.ID); err == nil {
					t.Fatal("immutable request or live snapshot accepted a mutation")
				}
			}
		}
	})
	t.Run("source_revocation_hides_cost_snapshots_without_relying_on_epoch_bumps", func(t *testing.T) {
		// A privileged synthetic mutation isolates the source check; real role
		// mutations also bump authorization_version. Do not cache either truth.
		exec("DELETE FROM role_actions WHERE org_id=$1 AND action='cost.read'", f.org)
		defer exec("INSERT INTO role_actions(org_id,role_id,action) SELECT org_id,id,'cost.read' FROM roles WHERE org_id=$1 AND key IN ('cost_recorder','cost_confirmer','cost_reverser','cost_reader','finance_reporter','finance_amortization_manager') ON CONFLICT DO NOTHING", f.org)
		for _, kind := range []string{"incurred", "amortization"} {
			record := ready[kind]
			page := data[core.Page[finance.ReportExport]](t, get(t, "/v1/finance/report-exports?kind="+kind, f.aliceToken, 200))
			if len(page.Items) != 0 || page.NextCursor != nil {
				t.Fatal("source-revoked snapshot is still listed")
			}
			get(t, "/v1/finance/report-exports/"+record.ID, f.aliceToken, 404)
			get(t, "/v1/finance/report-exports/"+record.ID+"/chunks?offset=17&length=1", f.aliceToken, 404)
			download(t, record, f.aliceToken, 404)
		}
	})
	t.Run("export_revocation_blocks_all_kinds_and_replay_before_mutating_jobs", func(t *testing.T) {
		type pending struct {
			record finance.ReportExport
			input  finance.ReportExportCreate
			key    string
		}
		pendingExports := []pending{}
		for _, kind := range []string{"incurred", "cash", "forecast", "amortization"} {
			input := finance.ReportExportCreate{Filters: query(kind), Reason: "worker must recheck current export authority"}
			key := core.NewID()
			r, v := f.with(t).request("POST", "/v1/finance/report-exports", f.aliceToken, key, input, nil)
			expect(t, r, 202, v)
			pendingExports = append(pendingExports, pending{data[finance.ReportExport](t, v), input, key})
		}
		exec("DELETE FROM role_actions WHERE org_id=$1 AND action='report.export'", f.org)
		defer exec("INSERT INTO role_actions(org_id,role_id,action) SELECT org_id,id,'report.export' FROM roles WHERE org_id=$1 AND key='finance_exporter' ON CONFLICT DO NOTHING", f.org)
		for _, item := range pendingExports {
			kind := item.input.Filters.Kind
			job := claim(t, item.record)
			if err := service.ProcessReportExport(ctx, job); err == nil {
				t.Fatal("revoked exporter generated a snapshot")
			}
			r, v := f.with(t).request("POST", "/v1/finance/report-exports", f.aliceToken, item.key, item.input, nil)
			expect(t, r, 404, v)
			if r.Header().Get("X-Idempotent-Replay") != "" {
				t.Fatal("revocation was bypassed by idempotent replay")
			}
			page := data[core.Page[finance.ReportExport]](t, get(t, "/v1/finance/report-exports?kind="+kind, f.aliceToken, 200))
			if len(page.Items) != 0 || page.NextCursor != nil {
				t.Fatal("revoked exporter retained visible history")
			}
			get(t, "/v1/finance/report-exports/"+ready[kind].ID, f.aliceToken, 404)
			get(t, "/v1/finance/report-exports/"+ready[kind].ID+"/chunks?offset=17&length=1", f.aliceToken, 404)
			download(t, ready[kind], f.aliceToken, 404)
			var snapshots int
			if err := f.owner.QueryRow(ctx, "SELECT count(*) FROM finance_report_snapshots WHERE org_id=$1 AND export_id=$2", f.org, item.record.ID).Scan(&snapshots); err != nil || snapshots != 0 {
				t.Fatal("failed worker left an authorization-invalid snapshot", err)
			}
		}
	})
	t.Run("organization_and_user_versions_continue_to_revoke_old_exports", func(t *testing.T) {
		actor, err := f.api.Identity.Authenticate(ctx, f.aliceToken)
		if err != nil {
			t.Fatal(err)
		}
		exec("UPDATE organizations SET authorization_version=authorization_version+1 WHERE id=$1", f.org)
		if _, err = service.ReportExports(ctx, actor, "amortization", "", "", 20); core.PublicError(err).Code != "AUTHORIZATION_CHANGED" {
			t.Fatal("stale in-flight actor bypassed organization version", err)
		}
		for _, kind := range []string{"incurred", "cash", "forecast", "amortization"} {
			v := get(t, "/v1/finance/report-exports/"+ready[kind].ID, f.aliceToken, 409)
			if v.Error == nil || v.Error.Code != "EXPORT_AUTHORIZATION_CHANGED" {
				t.Fatal("old export did not retain its original authority epoch")
			}
			page := data[core.Page[finance.ReportExport]](t, get(t, "/v1/finance/report-exports?kind="+kind, f.aliceToken, 200))
			if len(page.Items) != 0 || page.NextCursor != nil {
				t.Fatal("old authorization epoch still listed")
			}
		}
		actor, err = f.api.Identity.Authenticate(ctx, f.aliceToken)
		if err != nil {
			t.Fatal(err)
		}
		exec("UPDATE users SET auth_version=auth_version+1 WHERE org_id=$1 AND id=$2", f.org, f.alice)
		if _, err = service.ReportExports(ctx, actor, "amortization", "", "", 20); core.PublicError(err).Code != "AUTHORIZATION_CHANGED" {
			t.Fatal("stale actor bypassed user authorization version", err)
		}
		for _, kind := range []string{"incurred", "cash", "forecast", "amortization"} {
			get(t, "/v1/finance/report-exports/"+ready[kind].ID, f.aliceToken, 401)
			get(t, "/v1/finance/report-exports/"+ready[kind].ID+"/chunks?offset=17&length=1", f.aliceToken, 401)
		}
	})
}
