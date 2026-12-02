package httpapi

import (
	"bytes"
	"context"
	"fmt"
	"net/http/httptest"
	"strconv"
	"testing"
	"time"

	"copypaste.hk/platform/internal/core"
	"copypaste.hk/platform/internal/finance"
	"copypaste.hk/platform/internal/jobqueue"
	"copypaste.hk/platform/internal/party"
	"copypaste.hk/platform/internal/platform"
)

// Real owned PostgreSQL + HTTP + worker. Warming bytes never supplies authority.
// Synthetic privileged mutations below isolate one current guard at a time;
// original migrations/triggers stay intact except within a rolled-back corruption
// fixture, and no production connection or external object provider is used.
func TestOptimization176ExportCacheAuthority(t *testing.T) {
	u, formal, _, _, _ := restorationFixture(t, 15)
	f, ctx := u.f, context.Background()
	at := t
	run := func(name string, check func(*testing.T)) {
		t.Run(name, func(current *testing.T) {
			previous := at
			at = current
			defer func() { at = previous }()
			check(current)
		})
	}
	pid := *formal.File.ProjectID
	exec := func(sql string, args ...any) {
		at.Helper()
		if _, err := f.owner.Exec(ctx, sql, args...); err != nil {
			at.Fatal("isolated export fixture mutation failed")
		}
	}
	for _, role := range []string{"finance_reporter", "finance_exporter", "party_manager", "cost_recorder", "cost_confirmer"} {
		exec("INSERT INTO role_bindings(id,org_id,user_id,role_id,scope_type,classification_ceiling) SELECT gen_random_uuid(),$1,$2,id,'org','project_restricted' FROM roles WHERE org_id=$1 AND key=$3", f.org, f.alice, role)
	}
	f.aliceToken = memberMFAToken(f, "alice", "android")
	post := func(path string, in any, status int) response {
		at.Helper()
		r, v := f.request("POST", path, f.aliceToken, core.NewID(), in, nil)
		expect(t, r, status, v)
		return v
	}
	ptr := func(s string) *string { return &s }
	supplier := data[party.Party](t, post("/v1/parties", party.Create{Content: party.Content{Name: "Synthetic cache source", Kind: "organization", Relationships: []string{"supplier"}}, ProjectID: &pid, Classification: "project_restricted", Reason: "isolated current source check"}, 201))
	cost := data[finance.Cost](t, post("/v1/costs", finance.Create{Content: finance.Content{Title: "=Synthetic cache exact CSV", OccurredOn: ptr("2025-01-01"), Currency: ptr("HKD"), Amount: ptr("10"), Category: "software", Counterparty: &finance.PartyRef{PartyID: supplier.ID, RevisionID: supplier.CurrentRevisionID}, Allocations: []finance.Allocation{{ProjectID: &pid, Amount: "10"}}, EvidenceVersionIDs: []string{formal.Version.ID}}, SourceKey: "manual:" + core.NewID(), ProjectID: &pid, Classification: "project_restricted", Reason: "cache does not authorize source"}, 201))
	cost = data[finance.Cost](t, post("/v1/costs/"+cost.ID+"/confirm", finance.Base{ExpectedVersion: cost.Version, RevisionID: cost.CurrentRevisionID, ContentHash: cost.ContentHash, Reason: "fixed source"}, 200))
	record := data[finance.ReportExport](t, post("/v1/finance/report-exports", finance.ReportExportCreate{Filters: finance.ReportQuery{Kind: "incurred", From: "2025-01-01", To: "2025-02-01", Currency: "HKD", Query: "Synthetic cache", ProjectID: &pid}, Reason: "bounded warmed content guard fixture"}, 202))
	service := &finance.Service{DB: f.api.DB, Commands: platform.Commands{DB: f.api.DB}, Pager: platform.Pager{Key: f.api.Config.CursorKey}}
	queue := jobqueue.Queue{DB: f.api.DB}
	job, err := queue.Claim(ctx, []string{finance.ReportExportKind}, "reports", "optimization176-export", 2*time.Minute)
	if err != nil || job == nil || job.ID != record.JobID {
		at.Fatal("exact isolated export job unavailable")
	}
	if err = service.ProcessReportExport(ctx, *job); err != nil {
		at.Fatal("isolated export generation failed")
	}
	actor, err := f.api.Identity.Authenticate(ctx, f.aliceToken)
	if err != nil {
		at.Fatal("isolated actor unavailable")
	}
	first, err := service.DownloadReportExport(ctx, actor, record.ID)
	if err != nil || len(first.Content) == 0 || core.Digest(first.Content) != first.SHA256 {
		at.Fatal("cold current export failed byte oracle")
	}
	fixed := append([]byte(nil), first.Content...)
	// No mutable alias to resident content, even for a full legacy service caller.
	first.Content[0] ^= 0xff
	second, err := service.DownloadReportExport(ctx, actor, record.ID)
	if err != nil || !bytes.Equal(second.Content, fixed) {
		at.Fatal("caller mutated resident bytes")
	}
	full := func(token string) *httptest.ResponseRecorder {
		req := httptest.NewRequest("GET", "/v1/finance/report-exports/"+record.ID+"/download", nil)
		req.Header.Set("Authorization", "Bearer "+token)
		rec := httptest.NewRecorder()
		f.handler.ServeHTTP(rec, req)
		return rec
	}
	warm := full(f.aliceToken)
	if warm.Code != 200 || !bytes.Equal(warm.Body.Bytes(), fixed) || warm.Header().Get("Cache-Control") != "no-store" || warm.Header().Get("Content-Length") != strconv.Itoa(len(fixed)) || warm.Header().Get("X-Content-SHA256") != second.SHA256 {
		at.Fatal("HTTP warm content/header identity failed")
	}
	// Explicit response shape uses original API names; no new client contract.
	for _, offset := range []int{0, 1, len(fixed) - 1} {
		path := fmt.Sprintf("/v1/finance/report-exports/%s/chunks?offset=%d&length=17", record.ID, offset)
		rec, v := f.request("GET", path, f.aliceToken, "", nil, nil)
		expect(t, rec, 200, v)
		var part struct {
			finance.ReportDownload
			Offset      string `json:"offset"`
			Length      string `json:"length"`
			ChunkSHA256 string `json:"chunk_sha256"`
			Data        []byte `json:"data_base64"`
		}
		part = data[struct {
			finance.ReportDownload
			Offset      string `json:"offset"`
			Length      string `json:"length"`
			ChunkSHA256 string `json:"chunk_sha256"`
			Data        []byte `json:"data_base64"`
		}](t, v)
		want := fixed[offset:min(offset+17, len(fixed))]
		if !bytes.Equal(part.Data, want) || part.ChunkSHA256 != core.Digest(want) || part.Offset != strconv.Itoa(offset) || part.Length != strconv.Itoa(len(want)) || part.SHA256 != second.SHA256 {
			at.Fatal("warm range did not match independent full bytes")
		}
	}
	denyDirect := func(a core.Actor) {
		at.Helper()
		got, e := service.DownloadReportExport(ctx, a, record.ID)
		if e == nil || len(got.Content) != 0 {
			at.Fatal("warm bytes bypassed current service guard")
		}
	}
	denyHTTP := func() {
		at.Helper()
		r, _ := f.request("GET", "/v1/finance/report-exports/"+record.ID+"/chunks?offset=0&length=1", f.aliceToken, "", nil, nil)
		if r.Code < 400 {
			at.Fatal("warm chunk bypassed current HTTP guard")
		}
		if full(f.aliceToken).Code < 400 {
			at.Fatal("warm full bypassed current HTTP guard")
		}
	}
	restoreWarm := func() {
		at.Helper()
		got, e := service.DownloadReportExport(ctx, actor, record.ID)
		if e != nil || !bytes.Equal(got.Content, fixed) {
			at.Fatal("restored fixture authority changed immutable bytes")
		}
	}
	run("wrong owner channel and versions cannot borrow warm content", func(t *testing.T) {
		for _, a := range []core.Actor{func() core.Actor { v := actor; v.UserID = f.bob; return v }(), func() core.Actor { v := actor; v.Channel = "web"; return v }(), func() core.Actor { v := actor; v.AuthVersion++; return v }(), func() core.Actor { v := actor; v.OrgAuthVersion++; return v }(), func() core.Actor { v := actor; v.RunID = core.NewID(); return v }()} {
			denyDirect(a)
		}
	})
	run("session expiry remains current on a warm service", func(t *testing.T) {
		var expiry time.Time
		if e := f.owner.QueryRow(ctx, "SELECT expires_at FROM sessions WHERE id=$1", actor.SessionID).Scan(&expiry); e != nil {
			at.Fatal("session basis unavailable")
		}
		exec("UPDATE sessions SET expires_at=clock_timestamp()-interval '1 second' WHERE id=$1", actor.SessionID)
		defer exec("UPDATE sessions SET expires_at=$2 WHERE id=$1", actor.SessionID, expiry)
		denyDirect(actor)
		denyHTTP()
	})
	restoreWarm()
	run("source read rights checked after warming without epoch assumptions", func(t *testing.T) {
		rows, e := f.owner.Query(ctx, "SELECT role_id FROM role_actions WHERE org_id=$1 AND action='cost.read'", f.org)
		if e != nil {
			at.Fatal("role source unavailable")
		}
		var roles []string
		for rows.Next() {
			var id string
			if e = rows.Scan(&id); e != nil {
				rows.Close()
				at.Fatal("role source scan failed")
			}
			roles = append(roles, id)
		}
		e = rows.Err()
		rows.Close()
		if e != nil || len(roles) == 0 {
			at.Fatal("role source incomplete")
		}
		exec("DELETE FROM role_actions WHERE org_id=$1 AND action='cost.read'", f.org)
		defer func() {
			for _, id := range roles {
				exec("INSERT INTO role_actions(org_id,role_id,action) VALUES($1,$2,'cost.read') ON CONFLICT DO NOTHING", f.org, id)
			}
		}()
		denyDirect(actor)
		denyHTTP()
	})
	restoreWarm()
	run("current organization and user versions checked on every warm read", func(t *testing.T) {
		for _, kind := range []string{"organization", "user"} {
			if kind == "organization" {
				exec("UPDATE organizations SET authorization_version=authorization_version+1 WHERE id=$1", f.org)
				denyDirect(actor)
				exec("UPDATE organizations SET authorization_version=$2 WHERE id=$1", f.org, actor.OrgAuthVersion)
			} else {
				exec("UPDATE users SET auth_version=auth_version+1 WHERE org_id=$1 AND id=$2", f.org, f.alice)
				denyDirect(actor)
				exec("UPDATE users SET auth_version=$3 WHERE org_id=$1 AND id=$2", f.org, f.alice, actor.AuthVersion)
			}
		}
	})
	restoreWarm()
	run("periodic validation binds original content identity", func(t *testing.T) {
		if e := service.ValidateReportExport(ctx, actor, record.ID, second); e != nil {
			at.Fatal("current initial token rejected")
		}
		forged := finance.ReportDownload{ID: second.ID, Filename: second.Filename, SHA256: second.SHA256, Bytes: second.Bytes, Content: append([]byte(nil), fixed...)}
		if e := service.ValidateReportExport(ctx, actor, record.ID, forged); e == nil {
			at.Fatal("public metadata forged internal initial content identity")
		}
	})
	restoreWarm()
	// Corruption/expiry are isolated, privileged test observations of otherwise
	// immutable storage. All original triggers are reenabled in the same transaction;
	// rows are restored after each case, never by production code or a migration.
	changeImmutable := func(table, trigger, set string, args ...any) {
		at.Helper()
		tx, e := f.owner.Begin(ctx)
		if e != nil {
			at.Fatal("cannot begin isolated corruption fixture")
		}
		defer tx.Rollback(ctx)
		if _, e = tx.Exec(ctx, "ALTER TABLE "+table+" DISABLE TRIGGER "+trigger); e != nil {
			at.Fatal("isolated trigger selection refused")
		}
		if _, e = tx.Exec(ctx, "UPDATE "+table+" SET "+set+" WHERE "+map[string]string{"finance_report_exports": "id", "finance_report_snapshots": "export_id"}[table]+"=$1", append([]any{record.ID}, args...)...); e != nil {
			at.Fatal("isolated corruption change refused")
		}
		if _, e = tx.Exec(ctx, "ALTER TABLE "+table+" ENABLE TRIGGER "+trigger); e != nil {
			at.Fatal("isolated guard restoration failed")
		}
		if e = tx.Commit(ctx); e != nil {
			at.Fatal("isolated corruption transaction failed")
		}
	}
	run("snapshot raw hash remains checked despite resident bytes", func(t *testing.T) {
		var original string
		if e := f.owner.QueryRow(ctx, "SELECT snapshot_sha256 FROM finance_report_snapshots WHERE export_id=$1", record.ID).Scan(&original); e != nil {
			at.Fatal("snapshot hash unavailable")
		}
		changeImmutable("finance_report_snapshots", "immutable_finance_report_snapshot", "snapshot_sha256=$2", fmt.Sprintf("%064x", 0))
		defer changeImmutable("finance_report_snapshots", "immutable_finance_report_snapshot", "snapshot_sha256=$2", original)
		denyDirect(actor)
		denyHTTP()
		if service.ValidateReportExport(ctx, actor, record.ID, second) == nil {
			at.Fatal("periodic check trusted resident bytes over bad raw hash")
		}
	})
	restoreWarm()
	run("valid raw hash cannot authorize unknown snapshot scope", func(t *testing.T) {
		var payload, hash string
		if e := f.owner.QueryRow(ctx, "SELECT payload::text,snapshot_sha256 FROM finance_report_snapshots WHERE export_id=$1", record.ID).Scan(&payload, &hash); e != nil {
			at.Fatal("snapshot basis unavailable")
		}
		changeImmutable("finance_report_snapshots", "immutable_finance_report_snapshot", "payload=jsonb_set(payload,'{report,scope}','\"untrusted\"'::jsonb),snapshot_sha256=encode(sha256(convert_to(jsonb_set(payload,'{report,scope}','\"untrusted\"'::jsonb)::text,'UTF8')),'hex')")
		defer changeImmutable("finance_report_snapshots", "immutable_finance_report_snapshot", "payload=$2::jsonb,snapshot_sha256=$3", payload, hash)
		denyDirect(actor)
		denyHTTP()
	})
	restoreWarm()
	run("DB export expiry is checked while byte entry remains resident", func(t *testing.T) {
		var created, expiry time.Time
		if e := f.owner.QueryRow(ctx, "SELECT created_at,expires_at FROM finance_report_exports WHERE id=$1", record.ID).Scan(&created, &expiry); e != nil {
			at.Fatal("export expiry unavailable")
		}
		changeImmutable("finance_report_exports", "immutable_finance_report_export", "created_at=clock_timestamp()-interval '25 hours',expires_at=clock_timestamp()-interval '1 hour'")
		defer changeImmutable("finance_report_exports", "immutable_finance_report_export", "created_at=$2,expires_at=$3", created, expiry)
		denyDirect(actor)
		denyHTTP()
		if service.ValidateReportExport(ctx, actor, record.ID, second) == nil {
			at.Fatal("periodic check bypassed DB expiry")
		}
	})
	restoreWarm()
	run("ordinary logout invalidates warm service and HTTP", func(t *testing.T) {
		rec, v := f.request("POST", "/v1/auth/logout", f.aliceToken, core.NewID(), map[string]any{}, nil)
		expect(t, rec, 200, v)
		denyDirect(actor)
		denyHTTP()
	})
}
