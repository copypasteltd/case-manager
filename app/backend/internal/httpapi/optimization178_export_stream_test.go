package httpapi

import (
	"bytes"
	"context"
	"encoding/json"
	"errors"
	"io"
	"net/http"
	"net/http/httptest"
	"strings"
	"sync"
	"testing"
	"time"

	"copypaste.hk/platform/internal/core"
	"copypaste.hk/platform/internal/finance"
	"copypaste.hk/platform/internal/jobqueue"
	"copypaste.hk/platform/internal/party"
	"copypaste.hk/platform/internal/platform"
)

// All commands generate real ordinary records; snapshot/job guards remain enabled.
// Fixture construction and warm-up are outside the reported validation wait.
type optimization178ExportFixture struct {
	f       *fixture
	service *finance.Service
	record  finance.ReportExport
	actor   core.Actor
	want    finance.ReportDownload
}

func optimization178Post(t *testing.T, ctx context.Context, server *httptest.Server, token, path string, in any, status int) response {
	t.Helper()
	raw, err := json.Marshal(in)
	if err != nil {
		t.Fatal("synthetic command encoding failed")
	}
	bounded, cancel := context.WithTimeout(ctx, 15*time.Second)
	defer cancel()
	req, err := http.NewRequestWithContext(bounded, http.MethodPost, server.URL+path, bytes.NewReader(raw))
	if err != nil {
		t.Fatal("synthetic command construction failed")
	}
	req.Header.Set("Authorization", "Bearer "+token)
	req.Header.Set("Content-Type", "application/json")
	req.Header.Set("Idempotency-Key", core.NewID())
	res, err := server.Client().Do(req)
	if err != nil {
		t.Fatal("ordinary loopback command failed")
	}
	defer res.Body.Close()
	var out response
	if res.StatusCode != status || json.NewDecoder(res.Body).Decode(&out) != nil || out.Error != nil {
		t.Fatal("ordinary loopback command rejected")
	}
	return out
}

func optimization178Export(t *testing.T, fill string, rows int, collisionID string) optimization178ExportFixture {
	t.Helper()
	u, formal, _, _, _ := restorationFixture(t, 15)
	f, ctx := u.f, context.Background()
	for _, role := range []string{"finance_reporter", "finance_exporter", "party_manager", "cost_recorder", "cost_confirmer"} {
		if _, err := f.owner.Exec(ctx, "INSERT INTO role_bindings(id,org_id,user_id,role_id,scope_type,classification_ceiling) SELECT gen_random_uuid(),$1,$2,id,'org','project_restricted' FROM roles WHERE org_id=$1 AND key=$3", f.org, f.alice, role); err != nil {
			t.Fatal("isolated finance authority setup failed")
		}
	}
	f.aliceToken = memberMFAToken(f, "alice", "android")
	server := httptest.NewServer(f.handler)
	defer server.Close()
	post := func(path string, in any, status int) response {
		return optimization178Post(t, ctx, server, f.aliceToken, path, in, status)
	}
	pid := *formal.File.ProjectID
	supplier := data[party.Party](t, post("/v1/parties", party.Create{Content: party.Content{Name: "Synthetic stream supplier", Kind: "organization", Relationships: []string{"supplier"}}, ProjectID: &pid, Classification: "project_restricted", Reason: "isolated stream fixture"}, 201))
	date, currency, amount := "2025-01-01", "HKD", "10"
	for i := 0; i < rows; i++ {
		cost := data[finance.Cost](t, post("/v1/costs", finance.Create{Content: finance.Content{Title: strings.Repeat(fill, 200), OccurredOn: &date, Currency: &currency, Amount: &amount, Category: "software", Counterparty: &finance.PartyRef{PartyID: supplier.ID, RevisionID: supplier.CurrentRevisionID}, Allocations: []finance.Allocation{{ProjectID: &pid, Amount: "10"}}, EvidenceVersionIDs: []string{formal.Version.ID}}, SourceKey: "manual:" + core.NewID(), ProjectID: &pid, Classification: "project_restricted", Reason: "ordinary bounded stream source"}, 201))
		post("/v1/costs/"+cost.ID+"/confirm", finance.Base{ExpectedVersion: cost.Version, RevisionID: cost.CurrentRevisionID, ContentHash: cost.ContentHash, Reason: "fixed ordinary source"}, 200)
	}
	record := data[finance.ReportExport](t, post("/v1/finance/report-exports", finance.ReportExportCreate{Filters: finance.ReportQuery{Kind: "incurred", From: "2025-01-01", To: "2025-02-01", Currency: "HKD", ProjectID: &pid}, Reason: "synthetic immutable stream"}, 202))
	service := &finance.Service{DB: f.api.DB, Commands: platform.Commands{DB: f.api.DB}, Pager: platform.Pager{Key: f.api.Config.CursorKey}}
	queue := jobqueue.Queue{DB: f.api.DB}
	if collisionID != "" {
		// Clone the legal pending basis, not a snapshot. The exact-job INSERT
		// trigger and normal worker snapshot/fence triggers validate the fixed ID.
		tx, err := f.owner.Begin(ctx)
		if err != nil {
			t.Fatal("collision transaction unavailable")
		}
		defer tx.Rollback(ctx)
		payload, _ := json.Marshal(map[string]string{"export_id": collisionID})
		jobID, inserted, err := queue.Enqueue(ctx, tx, jobqueue.Input{OrgID: f.org, Kind: finance.ReportExportKind, Lane: "reports", DedupKey: "finance-report-export/" + collisionID, PayloadVersion: 1, Payload: payload, MaxAttempts: 4})
		if err != nil || !inserted {
			t.Fatal("fixed collision job rejected")
		}
		tag, err := tx.Exec(ctx, "INSERT INTO finance_report_exports(id,org_id,requester_id,channel,auth_version,authorization_version,filters,job_id,reason) SELECT $1,org_id,requester_id,channel,auth_version,authorization_version,filters,$2,reason FROM finance_report_exports WHERE org_id=$3 AND id=$4", collisionID, jobID, f.org, record.ID)
		if err != nil || tag.RowsAffected() != 1 || tx.Commit(ctx) != nil {
			t.Fatal("guarded pending collision basis rejected")
		}
		post("/v1/finance/report-exports/"+record.ID+"/cancel", map[string]string{"reason": "use separately guarded collision fixture"}, 200)
		record.ID, record.JobID = collisionID, jobID
	}
	job, err := queue.Claim(ctx, []string{finance.ReportExportKind}, "reports", "optimization178-export", 2*time.Minute)
	if err != nil || job == nil || job.ID != record.JobID {
		t.Fatal("exact export job unavailable")
	}
	if service.ProcessReportExport(ctx, *job) != nil {
		t.Fatal("ordinary export worker failed")
	}
	actor, err := f.api.Identity.Authenticate(ctx, f.aliceToken)
	if err != nil {
		t.Fatal("current export actor unavailable")
	}
	want, err := service.DownloadReportExport(ctx, actor, record.ID)
	if err != nil || len(want.Content) == 0 || core.Digest(want.Content) != want.SHA256 {
		t.Fatal("generated export failed full byte oracle")
	}
	return optimization178ExportFixture{f: f, service: service, record: record, actor: actor, want: want}
}

type optimization178StreamGate struct {
	flushed, release, returned chan struct{}
	once                       sync.Once
}

func (g *optimization178StreamGate) open() { g.once.Do(func() { close(g.release) }) }

type optimization178Writer struct {
	http.ResponseWriter
	ctx   context.Context
	gate  *optimization178StreamGate
	first bool
}

func (w *optimization178Writer) Flush() { w.ResponseWriter.(http.Flusher).Flush() }
func (w *optimization178Writer) Write(p []byte) (int, error) {
	n, err := w.ResponseWriter.Write(p)
	if !w.first {
		w.first = true
		if err != nil || n != 64<<10 {
			return n, io.ErrShortWrite
		}
		w.Flush() // Real loopback bytes precede the signal; no recorder substitutes.
		close(w.gate.flushed)
		select {
		case <-w.gate.release:
		case <-w.ctx.Done():
			return n, w.ctx.Err()
		}
	}
	return n, err
}
func optimization178Await(t *testing.T, ctx context.Context, ch <-chan struct{}) {
	t.Helper()
	select {
	case <-ch:
	case <-ctx.Done():
		t.Fatal("bounded stream synchronization expired")
	}
}
func optimization178Get(t *testing.T, ctx context.Context, server *httptest.Server, token, path string, gated bool) *http.Response {
	t.Helper()
	req, err := http.NewRequestWithContext(ctx, http.MethodGet, server.URL+path, nil)
	if err != nil {
		t.Fatal("loopback read construction failed")
	}
	req.Header.Set("Authorization", "Bearer "+token)
	req.Header.Set("Accept-Encoding", "identity")
	if gated {
		req.Header.Set("X-Optimization178-Gate", "1")
	}
	res, err := server.Client().Do(req)
	if err != nil {
		t.Fatal("loopback read failed")
	}
	return res
}
func optimization178Log(t *testing.T, metric map[string]any) {
	t.Helper()
	raw, err := json.Marshal(metric)
	if err != nil {
		t.Fatal("safe measurement encoding failed")
	}
	t.Log("MEASUREMENT178 " + string(raw))
}

func TestOptimization178ExportStream(t *testing.T) {
	x := optimization178Export(t, "界", 180, "")
	if len(x.want.Content) <= 128<<10 || len(x.want.Content) > 1<<20 {
		t.Fatal("ordinary stream fixture outside bounded size")
	}
	var sourceRoles []string
	if x.f.owner.QueryRow(context.Background(), "SELECT array_agg(role_id::text) FROM role_actions WHERE org_id=$1 AND action='cost.read'", x.f.org).Scan(&sourceRoles) != nil || len(sourceRoles) == 0 {
		t.Fatal("source authority basis unavailable")
	}
	// Logout is last: no revoked session is repaired or silently retried.
	for _, scenario := range []string{"complete", "source_revoked", "client_cancelled", "session_revoked"} {
		t.Run(scenario, func(t *testing.T) {
			g := &optimization178StreamGate{flushed: make(chan struct{}), release: make(chan struct{}), returned: make(chan struct{})}
			server := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
				if r.Header.Get("X-Optimization178-Gate") == "1" && strings.HasSuffix(r.URL.Path, "/download") {
					defer close(g.returned)
					x.f.handler.ServeHTTP(&optimization178Writer{ResponseWriter: w, ctx: r.Context(), gate: g}, r)
					return
				}
				x.f.handler.ServeHTTP(w, r)
			}))
			defer server.Close()
			ctx, cancel := context.WithTimeout(context.Background(), 15*time.Second)
			defer cancel()
			defer g.open()
			path := "/v1/finance/report-exports/" + x.record.ID + "/download"
			full := func() {
				t.Helper()
				res := optimization178Get(t, ctx, server, x.f.aliceToken, path, false)
				defer res.Body.Close()
				body, err := io.ReadAll(res.Body)
				if err != nil || res.StatusCode != 200 || res.ContentLength != int64(len(x.want.Content)) || res.Header.Get("X-Content-SHA256") != x.want.SHA256 || res.Header.Get("Cache-Control") != "no-store" || !bytes.Equal(body, x.want.Content) {
					t.Fatal("authorized complete loopback hash mismatch")
				}
			}
			full() // Warm the actual handler's private service, not just a second service.
			streamCtx, stopStream := context.WithCancel(ctx)
			defer stopStream()
			res := optimization178Get(t, streamCtx, server, x.f.aliceToken, path, true)
			defer res.Body.Close()
			if res.StatusCode != 200 || res.ContentLength != int64(len(x.want.Content)) || res.Header.Get("X-Content-SHA256") != x.want.SHA256 {
				t.Fatal("stream lost original full Content-Length/hash")
			}
			prefix := make([]byte, 64<<10)
			if _, err := io.ReadFull(res.Body, prefix); err != nil || !bytes.Equal(prefix, x.want.Content[:len(prefix)]) {
				t.Fatal("client did not receive the flushed exact prefix")
			}
			optimization178Await(t, ctx, g.flushed)
			type readResult struct {
				body []byte
				err  error
			}
			done := make(chan readResult, 1)
			go func() { tail, err := io.ReadAll(res.Body); done <- readResult{body: append(prefix, tail...), err: err} }()
			waitMS := int64(0)
			switch scenario {
			case "source_revoked":
				if _, err := x.f.owner.Exec(ctx, "DELETE FROM role_actions WHERE org_id=$1 AND action='cost.read'", x.f.org); err != nil {
					t.Fatal("source read revocation failed")
				}
				defer func() {
					restore, stop := context.WithTimeout(context.Background(), 15*time.Second)
					defer stop()
					if _, err := x.f.owner.Exec(restore, "INSERT INTO role_actions(org_id,role_id,action) SELECT $1,r,'cost.read' FROM unnest($2::uuid[]) r ON CONFLICT DO NOTHING", x.f.org, sourceRoles); err != nil {
						t.Error("isolated source authority restoration failed")
					}
				}()
			case "session_revoked":
				optimization178Post(t, ctx, server, x.f.aliceToken, "/v1/auth/logout", map[string]any{}, 200)
			case "client_cancelled":
				stopStream() // The request context, not a manual test release, opens the writer gate.
			}
			if scenario == "source_revoked" || scenario == "session_revoked" {
				// Production refresh remains periodic (>2s), not instantaneous zero-byte
				// revocation. Begin the 2.1s timer only after revocation has committed.
				start := time.Now()
				timer := time.NewTimer(2100 * time.Millisecond)
				defer timer.Stop()
				select {
				case <-timer.C:
				case <-ctx.Done():
					t.Fatal("validation cadence wait expired")
				}
				waitMS = time.Since(start).Milliseconds()
			}
			if scenario != "client_cancelled" {
				g.open()
			}
			var got readResult
			select {
			case got = <-done:
			case <-ctx.Done():
				t.Fatal("bounded stream read expired")
			}
			optimization178Await(t, ctx, g.returned) // handler download gate is released before a new request.
			readError, interrupted := "none", scenario != "complete"
			if interrupted {
				if len(got.body) != 64<<10 || !bytes.Equal(got.body, x.want.Content[:len(got.body)]) || core.Digest(got.body) == x.want.SHA256 {
					t.Fatal("interrupted body was not the bounded exact prefix")
				}
				if scenario == "client_cancelled" {
					if !errors.Is(got.err, context.Canceled) {
						t.Fatal("client cancellation was not observed by body reader")
					}
					readError = "context_cancelled"
					full() // Explicit subsequent currently legal request, never an automatic retry.
				} else {
					if !errors.Is(got.err, io.ErrUnexpectedEOF) {
						t.Fatal("truncated real HTTP body did not fail Content-Length")
					}
					readError = "unexpected_eof"
				}
			} else if got.err != nil || !bytes.Equal(got.body, x.want.Content) || core.Digest(got.body) != x.want.SHA256 {
				t.Fatal("positive complete stream failed full hash oracle")
			}
			optimization178Log(t, map[string]any{"kind": "export_stream", "scenario": scenario, "warm_cache": true, "expected_bytes": len(x.want.Content), "received_bytes": len(got.body), "full_sha256": x.want.SHA256, "received_sha256": core.Digest(got.body), "read_error": readError, "validation_wait_ms": waitMS, "interrupted": interrupted})
		})
	}
}

func TestOptimization178ExportDatabaseIsolation(t *testing.T) {
	left := optimization178Export(t, "甲", 1, "")
	right := optimization178Export(t, "乙", 1, left.record.ID)
	ctx, cancel := context.WithTimeout(context.Background(), 15*time.Second)
	defer cancel()
	var leftDB, rightDB string
	if left.f.api.DB.QueryRow(ctx, "SELECT current_database()").Scan(&leftDB) != nil || right.f.api.DB.QueryRow(ctx, "SELECT current_database()").Scan(&rightDB) != nil || leftDB == rightDB || left.f.api.DB == right.f.api.DB || left.service == right.service {
		t.Fatal("independent database/pool/service fixture not established")
	}
	if left.record.ID != right.record.ID || left.want.SHA256 == right.want.SHA256 || bytes.Equal(left.want.Content, right.want.Content) {
		t.Fatal("guarded same-export-ID different-content fixture not established")
	}
	// Independent singleton organizations are legitimate, unlike three orgs in
	// one schema. This is an export-ID collision, NOT a full cache-token collision:
	// organization, snapshot/CSV hashes and expiry are observed separate identities.
	for round := 0; round < 3; round++ {
		for _, x := range []optimization178ExportFixture{left, right} {
			got, err := x.service.DownloadReportExport(ctx, x.actor, x.record.ID)
			if err != nil || got.ID != left.record.ID || got.SHA256 != x.want.SHA256 || !bytes.Equal(got.Content, x.want.Content) {
				t.Fatal("warm cross-pool content mixed")
			}
			got.Content[0] ^= 0xff // A new caller-owned slice cannot mutate either resident cache.
		}
	}
	for _, x := range []optimization178ExportFixture{left, right} {
		got, err := x.service.DownloadReportExport(ctx, x.actor, x.record.ID)
		if err != nil || !bytes.Equal(got.Content, x.want.Content) {
			t.Fatal("caller mutation leaked into a private cache")
		}
		wrong := x.actor
		wrong.UserID = x.f.bob
		denied, err := x.service.DownloadReportExport(ctx, wrong, x.record.ID)
		if err == nil || len(denied.Content) != 0 {
			t.Fatal("wrong owner borrowed resident bytes")
		}
	}
	optimization178Log(t, map[string]any{"kind": "export_database_isolation", "database_count": 2, "export_id_collision": true, "org_id_collision": left.actor.OrgID == right.actor.OrgID, "service_instances": 2, "content_diff": true, "cross_pool_mix": false, "authorized_current": true})
}
