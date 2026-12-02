package httpapi

import (
	"bytes"
	"context"
	"encoding/json"
	"sort"
	"testing"
	"time"

	"copypaste.hk/platform/internal/core"
	"copypaste.hk/platform/internal/finance"
	"copypaste.hk/platform/internal/jobqueue"
	"copypaste.hk/platform/internal/party"
	"copypaste.hk/platform/internal/platform"
)

type exportList179Measurement struct {
	Kind                   string `json:"kind"`
	Scenario               string `json:"scenario"`
	PageSize               int    `json:"page_size"`
	Page                   string `json:"page"`
	Repeat                 int    `json:"repeat"`
	WallNS                 int64  `json:"wall_ns"`
	SQLClientObserved      uint64 `json:"sql_client_observed"`
	Rows                   int    `json:"rows"`
	HasNext                bool   `json:"has_next"`
	SeedExports            int    `json:"seed_exports"`
	SeedJobs               int    `json:"seed_jobs"`
	SeedSnapshots          int    `json:"seed_snapshots"`
	SeedSourceRecords      int    `json:"seed_source_records"`
	SeedSnapshotReferences int    `json:"seed_snapshot_references"`
	SeedOracleEqual        bool   `json:"seed_oracle_equal"`
	DetailOracleEqual      bool   `json:"detail_oracle_equal"`
	CompleteInventoryEqual bool   `json:"complete_inventory_equal"`
}

// Baseline only: ordinary API creates and exact queue/worker snapshot publication.
// All setup, authentication, seed inventory, detail oracles and traversal are untimed.
func TestOptimization179ReportExportListBaseline(t *testing.T) {
	t.Setenv("CP_OBSERVABILITY_ENABLED", "true")
	t.Setenv("CP_OBSERVABILITY_SAMPLE_EVERY", "1")
	u, formal, _, _, _ := restorationFixture(t, 15)
	f, ctx := u.f, context.Background()
	check := func(ok bool) {
		t.Helper()
		if !ok {
			t.Fatal("measurement179 export list invariant failed")
		}
	}
	exec := func(sql string, args ...any) {
		t.Helper()
		_, err := f.owner.Exec(ctx, sql, args...)
		check(err == nil) // Never log SQL, identities, passwords or raw errors.
	}
	observed := platform.ReadDatabaseObservation(f.api.DB)
	check(observed.Enabled && observed.SampleEvery == 1)
	for _, role := range []string{"finance_reporter", "finance_exporter", "party_manager", "cost_recorder", "cost_confirmer"} {
		exec("INSERT INTO role_bindings(id,org_id,user_id,role_id,scope_type,classification_ceiling) SELECT gen_random_uuid(),$1,$2,id,'org','project_restricted' FROM roles WHERE org_id=$1 AND key=$3", f.org, f.alice, role)
	}
	f.aliceToken = memberMFAToken(f, "alice", "android")
	post := func(path string, input any, status int) response {
		t.Helper()
		r, v := f.request("POST", path, f.aliceToken, core.NewID(), input, nil)
		check(r.Code == status && v.Error == nil)
		return v
	}
	auth := func(token string) core.Actor {
		t.Helper()
		a, err := f.api.Identity.Authenticate(ctx, token)
		check(err == nil)
		return a
	}
	pid := *formal.File.ProjectID
	supplier := data[party.Party](t, post("/v1/parties", party.Create{Content: party.Content{Name: "Synthetic list supplier", Kind: "organization", Relationships: []string{"supplier"}}, ProjectID: &pid, Classification: "project_restricted", Reason: "isolated ordinary report source"}, 201))
	date, currency, amount := "2025-01-01", "HKD", "10"
	cost := data[finance.Cost](t, post("/v1/costs", finance.Create{Content: finance.Content{Title: "Synthetic list source", OccurredOn: &date, Currency: &currency, Amount: &amount, Category: "software", Counterparty: &finance.PartyRef{PartyID: supplier.ID, RevisionID: supplier.CurrentRevisionID}, Allocations: []finance.Allocation{{ProjectID: &pid, Amount: "10"}}, EvidenceVersionIDs: []string{formal.Version.ID}}, SourceKey: "manual:" + core.NewID(), ProjectID: &pid, Classification: "project_restricted", Reason: "ordinary one-source baseline"}, 201))
	cost = data[finance.Cost](t, post("/v1/costs/"+cost.ID+"/confirm", finance.Base{ExpectedVersion: cost.Version, RevisionID: cost.CurrentRevisionID, ContentHash: cost.ContentHash, Reason: "fixed ordinary source"}, 200))
	service := &finance.Service{DB: f.api.DB, Commands: platform.Commands{DB: f.api.DB}, Pager: platform.Pager{Key: f.api.Config.CursorKey}}
	queue := jobqueue.Queue{DB: f.api.DB}
	filters := finance.ReportQuery{Kind: "incurred", From: "2025-01-01", To: "2025-02-01", Currency: "HKD", ProjectID: &pid}
	created := map[string]string{}
	for i := 0; i < 101; i++ {
		record := data[finance.ReportExport](t, post("/v1/finance/report-exports", finance.ReportExportCreate{Filters: filters, Reason: "bounded ordinary list baseline"}, 202))
		job, err := queue.Claim(ctx, []string{finance.ReportExportKind}, "reports", "optimization179-list", 2*time.Minute)
		check(err == nil && job != nil && job.ID == record.JobID)
		check(service.ProcessReportExport(ctx, *job) == nil)
		_, duplicate := created[record.ID]
		check(!duplicate)
		created[record.ID] = record.JobID
	}
	// Independent owner inventory: no list query, list predicate or list ordering reused.
	rows, err := f.owner.Query(ctx, "SELECT id,job_id,filters,created_at,expires_at FROM finance_report_exports WHERE org_id=$1", f.org)
	check(err == nil)
	seeds := []finance.ReportExport{}
	for rows.Next() {
		var item finance.ReportExport
		var raw []byte
		check(rows.Scan(&item.ID, &item.JobID, &raw, &item.CreatedAt, &item.ExpiresAt) == nil)
		check(json.Unmarshal(raw, &item.Filters) == nil && created[item.ID] == item.JobID)
		seeds = append(seeds, item)
	}
	err = rows.Err()
	rows.Close()
	check(err == nil && len(seeds) == 101 && len(created) == 101)
	refs := 0
	for i := range seeds {
		s := &seeds[i]
		check(f.owner.QueryRow(ctx, "SELECT state,attempt,last_error FROM jobs WHERE org_id=$1 AND id=$2", f.org, s.JobID).Scan(&s.State, &s.Attempt, &s.ErrorCode) == nil)
		var raw []byte
		check(f.owner.QueryRow(ctx, "SELECT payload,row_count,csv_bytes,csv_sha256 FROM finance_report_snapshots WHERE org_id=$1 AND export_id=$2", f.org, s.ID).Scan(&raw, &s.RowCount, &s.CSVBytes, &s.CSVSHA256) == nil)
		var snapshot struct {
			Report struct {
				Filters finance.ReportQuery
				Summary struct {
					AsOf time.Time `json:"as_of"`
				}
				Items []finance.ReportSource
			}
			References []struct {
				Kind       string
				ID         string
				RevisionID string `json:"revision_id"`
			}
		}
		check(json.Unmarshal(raw, &snapshot) == nil && len(snapshot.References) == 1 && len(snapshot.Report.Items) == 1)
		ref := snapshot.References[0]
		check(ref.Kind == "cost" && ref.ID == cost.ID && ref.RevisionID == cost.CurrentRevisionID)
		check(snapshot.Report.Items[0].ResourceID == cost.ID && snapshot.Report.Items[0].RevisionID == cost.CurrentRevisionID)
		check(s.State == "succeeded" && s.Attempt == 1 && s.ErrorCode == nil && s.ExpiresAt.After(time.Now()))
		check(s.RowCount != nil && *s.RowCount == 1 && s.CSVBytes != nil && *s.CSVBytes > 0 && s.CSVSHA256 != nil)
		s.AsOf, s.CanCancel, s.CanDownload = &snapshot.Report.Summary.AsOf, false, true
		refs += len(snapshot.References)
	}
	sort.Slice(seeds, func(i, j int) bool {
		if seeds[i].CreatedAt.Equal(seeds[j].CreatedAt) {
			return seeds[i].ID > seeds[j].ID
		}
		return seeds[i].CreatedAt.After(seeds[j].CreatedAt)
	})
	var exports, jobs, snapshots, sources int
	check(f.owner.QueryRow(ctx, "SELECT (SELECT count(*) FROM finance_report_exports WHERE org_id=$1),(SELECT count(*) FROM jobs WHERE org_id=$1 AND kind=$2),(SELECT count(*) FROM finance_report_snapshots WHERE org_id=$1),(SELECT count(*) FROM actual_cost_entries WHERE org_id=$1)", f.org, finance.ReportExportKind).Scan(&exports, &jobs, &snapshots, &sources) == nil)
	check(exports == 101 && jobs == 101 && snapshots == 101 && sources == 1 && refs == 101)
	equal := func(a, b finance.ReportExport) bool {
		// Compare instants independently of PG/JSON display time zones.
		a.CreatedAt, a.ExpiresAt = a.CreatedAt.UTC(), a.ExpiresAt.UTC()
		b.CreatedAt, b.ExpiresAt = b.CreatedAt.UTC(), b.ExpiresAt.UTC()
		if a.AsOf != nil {
			at := a.AsOf.UTC()
			a.AsOf = &at
		}
		if b.AsOf != nil {
			at := b.AsOf.UTC()
			b.AsOf = &at
		}
		left, e1 := json.Marshal(a)
		right, e2 := json.Marshal(b)
		return e1 == nil && e2 == nil && bytes.Equal(left, right) // All 14 fields, including every pointer/null.
	}
	verify := func(page core.Page[finance.ReportExport], actor core.Actor, start, size int) (bool, bool) {
		end := start + size
		if end > len(seeds) {
			end = len(seeds)
		}
		seedOK := len(page.Items) == end-start && (page.NextCursor != nil) == (end < len(seeds))
		detailOK := true
		for i, item := range page.Items {
			seedOK = seedOK && start+i < len(seeds) && equal(item, seeds[start+i])
			detail, detailErr := service.ReportExport(ctx, actor, item.ID)
			detailOK = detailOK && detailErr == nil && equal(item, detail)
		}
		return seedOK, detailOK
	}
	var firstCursor string
	for _, size := range []int{20, 100} {
		cursor, at := "", 0
		seen := map[string]bool{}
		complete := true
		for pages := 0; ; pages++ {
			check(pages < 102)
			actor := auth(f.aliceToken)
			page, callErr := service.ReportExports(ctx, actor, "incurred", "succeeded", cursor, size)
			seedOK, detailOK := verify(page, actor, at, size)
			check(callErr == nil && seedOK && detailOK)
			for _, item := range page.Items {
				check(!seen[item.ID])
				seen[item.ID] = true
			}
			at += len(page.Items)
			if page.NextCursor == nil {
				complete = at == len(seeds) && len(seen) == 101
				break
			}
			cursor = *page.NextCursor
		}
		check(complete)
		for repeat := 1; repeat <= 3; repeat++ {
			cursor, at = "", 0
			for _, label := range []string{"first", "next"} {
				actor := auth(f.aliceToken)
				measuredCtx, request := platform.ObserveRequestDatabase(ctx)
				started := time.Now()
				page, callErr := service.ReportExports(measuredCtx, actor, "incurred", "succeeded", cursor, size)
				wall := time.Since(started).Nanoseconds()
				var sql uint64
				for _, metric := range request.Snapshot() {
					if metric.Operation == "sql_client" {
						sql = metric.Observed
					}
				}
				// The actual observer includes BEGIN/COMMIT; no static N+3 or gain assertion.
				seedOK, detailOK := verify(page, actor, at, size)
				record := exportList179Measurement{Kind: "report_export_list", Scenario: "ready", PageSize: size, Page: label, Repeat: repeat, WallNS: wall, SQLClientObserved: sql, Rows: len(page.Items), HasNext: page.NextCursor != nil, SeedExports: exports, SeedJobs: jobs, SeedSnapshots: snapshots, SeedSourceRecords: sources, SeedSnapshotReferences: refs, SeedOracleEqual: callErr == nil && seedOK, DetailOracleEqual: callErr == nil && detailOK, CompleteInventoryEqual: complete}
				raw, marshalErr := json.Marshal(record)
				check(marshalErr == nil)
				t.Log("MEASUREMENT179 " + string(raw))
				check(callErr == nil && seedOK && detailOK && sql > 0 && wall > 0)
				at += len(page.Items)
				if label == "first" {
					check(page.NextCursor != nil)
					cursor = *page.NextCursor
					firstCursor = cursor
				}
			}
		}
	}
	// Bounded negative checks use this same immutable fixture, outside measurements.
	actor := auth(f.aliceToken)
	other := auth(f.login("bob", "android").AccessToken)
	page, err := service.ReportExports(ctx, other, "", "", "", 20)
	check(err == nil && len(page.Items) == 0 && page.NextCursor == nil)
	for _, filter := range [][2]string{{"cash", "succeeded"}, {"incurred", "queued"}} {
		page, err = service.ReportExports(ctx, actor, filter[0], filter[1], "", 20)
		check(err == nil && len(page.Items) == 0 && page.NextCursor == nil)
		_, err = service.ReportExports(ctx, actor, filter[0], filter[1], firstCursor, 20)
		check(err != nil && core.PublicError(err).Code == "INVALID_CURSOR")
	}
	for _, field := range []string{"organization", "user"} {
		if field == "organization" {
			exec("UPDATE organizations SET authorization_version=authorization_version+1 WHERE id=$1", f.org)
		} else {
			exec("UPDATE users SET auth_version=auth_version+1 WHERE org_id=$1 AND id=$2", f.org, f.alice)
		}
		_, err = service.ReportExports(ctx, actor, "", "", "", 20)
		check(err != nil && core.PublicError(err).Code == "AUTHORIZATION_CHANGED")
		if field == "organization" {
			exec("UPDATE organizations SET authorization_version=$2 WHERE id=$1", f.org, actor.OrgAuthVersion)
		} else {
			exec("UPDATE users SET auth_version=$3 WHERE org_id=$1 AND id=$2", f.org, f.alice, actor.AuthVersion)
		}
	}
	// Remove only the source action, not export/read authority or immutable guards.
	roles, err := f.owner.Query(ctx, "SELECT role_id FROM role_actions WHERE org_id=$1 AND action='cost.read'", f.org)
	check(err == nil)
	var roleIDs []string
	for roles.Next() {
		var id string
		check(roles.Scan(&id) == nil)
		roleIDs = append(roleIDs, id)
	}
	err = roles.Err()
	roles.Close()
	check(err == nil && len(roleIDs) > 0)
	exec("DELETE FROM role_actions WHERE org_id=$1 AND action='cost.read'", f.org)
	defer func() {
		for _, id := range roleIDs {
			exec("INSERT INTO role_actions(org_id,role_id,action) VALUES($1,$2,'cost.read') ON CONFLICT DO NOTHING", f.org, id)
		}
	}()
	page, err = service.ReportExports(ctx, actor, "incurred", "succeeded", "", 100)
	check(err == nil && len(page.Items) == 0 && page.NextCursor == nil)
	_, err = service.ReportExport(ctx, actor, seeds[0].ID)
	check(err != nil)
	var unexpired int
	check(f.owner.QueryRow(ctx, "SELECT count(*) FROM finance_report_exports WHERE org_id=$1 AND expires_at>clock_timestamp()", f.org).Scan(&unexpired) == nil && unexpired == 101)
	// Expired source-bypass/metadata clearing remains original semantics; creating
	// aged immutable records is intentionally not forged in this ready-only baseline.
}
