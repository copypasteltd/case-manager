package httpapi

import (
	"context"
	"io"
	"log/slog"
	"testing"
	"time"

	"copypaste.hk/platform/internal/core"
	"copypaste.hk/platform/internal/filescan"
	"copypaste.hk/platform/internal/jobqueue"
	"copypaste.hk/platform/internal/project"
	"copypaste.hk/platform/internal/uploadworker"
)

type templateInitializationFixture struct {
	u              *uploadFixture
	p              project.Project
	worker         *project.TemplateFileWorker
	source, target *contentFixtureCloud
	admin          string
}

func newTemplateInitializationFixture(t *testing.T) *templateInitializationFixture {
	t.Helper()
	u := newUploadFixture(t)
	configureStorageTargets(u)
	f := u.f
	admin := f.administratorToken()
	in := project.TemplateCreate{Key: "literal-" + core.NewID()[:8], Reason: "Synthetic literal files, no company rules", TemplateContent: project.TemplateContent{Name: "Neutral template", Schema: project.TemplateSchema{Folders: []string{}, Tasks: []project.TemplateTask{}, Milestones: []project.TemplateMilestone{}, Files: []project.TemplateFile{{Key: "scope", Folder: "工作资料", Name: "scope.md", MediaType: "text/markdown", Content: "# 明确范围\nReviewed by a human, no interpolation.\n"}}}}}
	r, v := f.request("POST", "/v1/project-templates", admin, core.NewID(), in, nil)
	expect(t, r, 201, v)
	draft := data[project.Template](t, v)
	r, v = f.request("POST", "/v1/project-templates/"+draft.ID+"/publish", admin, core.NewID(), project.TemplateAction{ExpectedVersion: draft.Version, ContentHash: draft.ContentHash, Reason: "Publish exact neutral literal bytes"}, nil)
	expect(t, r, 200, v)
	r, v = f.request("POST", "/v1/projects", f.aliceToken, core.NewID(), project.Create{Name: "Literal template project", Scope: "Synthetic exact initialization", Type: "general", OwnerID: f.alice, Classification: "project_restricted", TemplateID: &draft.ID}, nil)
	expect(t, r, 201, v)
	p := data[project.Project](t, v)
	if p.InitializationState != "pending" {
		t.Fatal("queued bytes were falsely reported complete", p)
	}
	from := &contentFixtureCloud{promotionCloud: &promotionCloud{integrityCloud: &integrityCloud{uploadCloudFixture: u.cloud}}, stored: map[string]map[int][]byte{}}
	to := &contentFixtureCloud{promotionCloud: newPromotionCloud(u), stored: map[string]map[int][]byte{}}
	return &templateInitializationFixture{u: u, p: p, admin: admin, source: from, target: to, worker: &project.TemplateFileWorker{Projects: f.api.Projects, Uploads: u.service, Writer: from}}
}
func (x *templateInitializationFixture) view(t *testing.T, token string) project.Initialization {
	t.Helper()
	r, v := x.u.f.request("GET", "/v1/projects/"+x.p.ID+"/initialization", token, "", nil, nil)
	expect(t, r, 200, v)
	return data[project.Initialization](t, v)
}
func (x *templateInitializationFixture) step(t *testing.T, fail bool) jobqueue.Job {
	t.Helper()
	ctx := context.Background()
	f := x.u.f
	// Controlled test clock eligibility, not a sleep or a running service.
	if _, err := f.owner.Exec(ctx, "UPDATE jobs SET available_at=clock_timestamp() WHERE org_id=$1 AND lane=$2 AND state='queued'", f.org, project.TemplateFileLane); err != nil {
		t.Fatal(err)
	}
	j, err := x.u.service.Queue.Claim(ctx, project.TemplateFileJobKinds, project.TemplateFileLane, "template-fixture", 2*time.Minute)
	if err != nil || j == nil {
		t.Fatal("template checkpoint missing", err)
	}
	err = x.worker.Process(ctx, *j)
	if fail {
		if err == nil {
			t.Fatal("expected fixed attempt to stop")
		}
		if e := x.worker.Fail(ctx, *j, err); e != nil {
			t.Fatal("failure not recorded atomically", e)
		}
	} else if err != nil {
		t.Fatal(err)
	}
	return *j
}
func (x *templateInitializationFixture) ordinary(t *testing.T, mode string, scanner filescan.Scanner) {
	t.Helper()
	logger := slog.New(slog.NewJSONHandler(io.Discard, nil))
	r := &uploadworker.Runner{Service: x.u.service, Store: x.source, TargetStore: x.target, Owner: "template-ordinary-fixture", Mode: mode, Scanner: scanner, Logger: logger}
	if worked, err := r.RunOne(context.Background()); err != nil || !worked {
		t.Fatal("ordinary pipeline checkpoint missing", mode, worked, err)
	}
}
func (x *templateInitializationFixture) toScan(t *testing.T, scanner filescan.Scanner) {
	x.step(t, false)                       // creates only an ordinary upload, not a file
	x.ordinary(t, "control", nil)          // original prepare fixes multipart identity
	x.step(t, false)                       // literal WritePart -> ordinary Ack/Finalize
	x.ordinary(t, "control", nil)          // original complete/frozen source
	x.ordinary(t, "verify-small", scanner) // original full hash + real scanner result
}
func TestProjectTemplateInitialization(t *testing.T) {
	ctx := context.Background()
	t.Run("literal bytes require normal scan promotion and exact atomic first version", func(t *testing.T) {
		x := newTemplateInitializationFixture(t)
		f := x.u.f
		initial := x.view(t, f.aliceToken)
		if len(initial.Items) != 1 || initial.Version != 1 || initial.Items[0].State != "pending" || initial.Items[0].FileID != nil {
			t.Fatal(initial)
		}
		// Even otherwise empty projects cannot hide the selected pending documents by closing.
		r0, v0 := f.request("POST", "/v1/projects/"+x.p.ID+"/transition", f.aliceToken, core.NewID(), project.Transition{ExpectedVersion: x.p.Version, Action: "activate", Reason: "Start synthetic project"}, nil)
		expect(t, r0, 200, v0)
		active := data[project.Project](t, v0)
		r0, v0 = f.request("POST", "/v1/projects/"+x.p.ID+"/transition", f.aliceToken, core.NewID(), project.Transition{ExpectedVersion: active.Version, Action: "close", Reason: "Must not hide pending initialization"}, nil)
		expect(t, r0, 422, v0)
		if v0.Error.Code != "INITIALIZATION_INCOMPLETE" {
			t.Fatal(v0.Error)
		}
		x.toScan(t, cleanIntegrityScanner())
		current := x.view(t, f.aliceToken)
		if current.State == "complete" || current.Items[0].FileVersionID != nil {
			t.Fatal("scan alone manufactured formal file", current)
		}
		if current.Items[0].UploadID == nil {
			t.Fatal("fixed upload reference missing")
		}
		uploadID := *current.Items[0].UploadID
		r, v := f.request("GET", "/v1/uploads/"+uploadID, f.aliceToken, "", nil, nil)
		expect(t, r, 404, v)
		r, v = f.request("POST", "/v1/uploads/"+uploadID+"/commit", f.aliceToken, core.NewID(), map[string]any{"expected_version": 1, "sha256": initial.Items[0].SHA256}, nil)
		expect(t, r, 404, v)
		x.ordinary(t, "promote-small", nil)
		x.step(t, false)
		done := x.view(t, f.aliceToken)
		if done.State != "complete" || done.Items[0].State != "complete" || done.Items[0].FileID == nil || done.Items[0].FileVersionID == nil || done.Items[0].ErrorCode != nil {
			t.Fatal("missing exact completion", done)
		}
		var sha, source, scan string
		var seq int64
		if err := f.owner.QueryRow(ctx, "SELECT sha256,source,scan_state,seq FROM file_versions WHERE org_id=$1 AND id=$2", f.org, *done.Items[0].FileVersionID).Scan(&sha, &source, &scan, &seq); err != nil || sha != done.Items[0].SHA256 || source != "upload" || scan != "clean" || seq != 1 {
			t.Fatal("ordinary byte provenance mismatch", sha, source, scan, seq, err)
		}
		r, v = f.request("GET", "/v1/projects/"+x.p.ID+"/initialization/history?limit=2", f.aliceToken, "", nil, nil)
		expect(t, r, 200, v)
		history := data[core.Page[project.InitializationEvent]](t, v)
		if len(history.Items) != 2 || history.Items[0].Kind != "completed" || history.Items[0].Snapshot.CanRetry || history.Items[0].Snapshot.Version != history.Items[0].Version || history.NextCursor == nil {
			t.Fatal("incomplete immutable history", history)
		}
		if _, err := f.api.DB.Exec(ctx, "UPDATE project_initialization_events SET reason='rewrite' WHERE org_id=$1", f.org); err == nil {
			t.Fatal("history mutable")
		}
		if _, err := f.api.DB.Exec(ctx, "UPDATE project_template_files SET content='overwrite' WHERE org_id=$1", f.org); err == nil {
			t.Fatal("completed source mutable")
		}
		r, v = f.request("POST", "/v1/projects/"+x.p.ID+"/initialization/retry", f.aliceToken, core.NewID(), project.InitializationRetry{ExpectedVersion: done.Version, BasisHash: done.BasisHash, Reason: "Do not duplicate completed file"}, nil)
		if r.Code != 403 && r.Code != 409 {
			t.Fatal("completed file accepted another retry", r.Code, v)
		}
	})
	t.Run("disabled scanner is a visible failure and never a clean or waived template", func(t *testing.T) {
		x := newTemplateInitializationFixture(t)
		x.toScan(t, filescan.Disabled{})
		x.step(t, true)
		failed := x.view(t, x.u.f.aliceToken)
		if failed.State != "partial_failed" || failed.Items[0].State != "failed" || failed.Items[0].ErrorCode == nil || *failed.Items[0].ErrorCode != "TEMPLATE_SCAN_REQUIRED" || failed.Items[0].FileID != nil {
			t.Fatal("scan failure was hidden", failed)
		}
		var count int
		if err := x.u.f.owner.QueryRow(ctx, "SELECT count(*) FROM files f JOIN folders d ON d.org_id=f.org_id AND d.id=f.folder_id WHERE f.org_id=$1 AND d.project_id=$2", x.u.f.org, x.p.ID).Scan(&count); err != nil || count != 0 {
			t.Fatal("unscanned formal bytes", count, err)
		}
	})
	t.Run("logout stops original authority and fresh MFA retry uses new attempt and upload", func(t *testing.T) {
		x := newTemplateInitializationFixture(t)
		f := x.u.f
		x.step(t, false)
		before := x.view(t, f.aliceToken)
		oldUpload := *before.Items[0].UploadID
		actor, err := f.api.Identity.Authenticate(ctx, f.aliceToken)
		if err != nil {
			t.Fatal(err)
		}
		r, v := f.request("POST", "/v1/auth/logout", f.aliceToken, core.NewID(), map[string]any{}, nil)
		expect(t, r, 200, v)
		x.step(t, true)
		token := f.login("alice", "android").AccessToken
		failed := x.view(t, token)
		if failed.Items[0].State != "needs_reauthorization" || failed.Items[0].FileID != nil {
			t.Fatal("old session continued", failed)
		}
		input := project.InitializationRetry{ExpectedVersion: failed.Version, BasisHash: failed.BasisHash, Reason: "Review fixed manifest and authorize this current login"}
		r, v = f.request("POST", "/v1/projects/"+x.p.ID+"/initialization/retry", token, core.NewID(), input, nil)
		expect(t, r, 403, v)
		currentActor, err := f.api.Identity.Authenticate(ctx, token)
		if err != nil {
			t.Fatal(err)
		}
		if _, err = f.owner.Exec(ctx, "UPDATE sessions SET mfa_verified_at=clock_timestamp() WHERE org_id=$1 AND id=$2", f.org, currentActor.SessionID); err != nil {
			t.Fatal(err)
		}
		key := core.NewID()
		r, v = f.request("POST", "/v1/projects/"+x.p.ID+"/initialization/retry", token, key, input, nil)
		expect(t, r, 202, v)
		retry := data[project.Initialization](t, v)
		if retry.Items[0].ID != failed.Items[0].ID || retry.Items[0].SHA256 != failed.Items[0].SHA256 || retry.Items[0].UploadID != nil || retry.Items[0].State != "pending" {
			t.Fatal("retry replaced source or reused old upload", retry)
		}
		r, v = f.request("POST", "/v1/projects/"+x.p.ID+"/initialization/retry", token, key, input, nil)
		expect(t, r, 202, v)
		if data[project.Initialization](t, v).Version != retry.Version || r.Header().Get("X-Idempotent-Replay") != "true" {
			t.Fatal("retry replay duplicated", v)
		}
		changed := input
		changed.Reason = "different"
		r, v = f.request("POST", "/v1/projects/"+x.p.ID+"/initialization/retry", token, key, changed, nil)
		expect(t, r, 409, v)
		var count int
		var session string
		if err = f.owner.QueryRow(ctx, "SELECT count(*),max(session_id::text) FILTER(WHERE attempt=2) FROM project_template_file_attempts WHERE org_id=$1", f.org).Scan(&count, &session); err != nil || count != 2 || session != currentActor.SessionID || session == actor.SessionID {
			t.Fatal("attempt authority was not renewed explicitly", count, session, err)
		}
		x.step(t, false)
		after := x.view(t, token)
		if after.Items[0].UploadID == nil || *after.Items[0].UploadID == oldUpload {
			t.Fatal("old failed upload recycled", after)
		}
	})
	t.Run("old project without files remains complete and has no invented history", func(t *testing.T) {
		f := setup(t)
		p := f.createProject("No literal files", nil)
		r, v := f.request("GET", "/v1/projects/"+p.ID+"/initialization", f.aliceToken, "", nil, nil)
		expect(t, r, 200, v)
		value := data[project.Initialization](t, v)
		if value.Version != 1 || value.State != "complete" || len(value.Items) != 0 || value.CanRetry {
			t.Fatal(value)
		}
		r, v = f.request("GET", "/v1/projects/"+p.ID+"/initialization/history", f.aliceToken, "", nil, nil)
		expect(t, r, 200, v)
		if len(data[core.Page[project.InitializationEvent]](t, v).Items) != 0 {
			t.Fatal("legacy history fabricated")
		}
		r, v = f.request("GET", "/v1/projects/"+p.ID+"/initialization?content=true", f.aliceToken, "", nil, nil)
		expect(t, r, 422, v)
	})
}
