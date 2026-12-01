package httpapi

import (
	"context"
	"encoding/json"
	"strings"
	"testing"
	"time"

	"copypaste.hk/platform/internal/agent"
	"copypaste.hk/platform/internal/agentworker"
	"copypaste.hk/platform/internal/core"
	"copypaste.hk/platform/internal/project"
)

// Uses the real native PG/HTTP commands and controlled ExecutionTool lease.
// Storage work reuses ordinary upload/scan/promotion fixtures, never a provider.
type agentTemplateInitializationFixture struct {
	x            *templateInitializationFixture
	service      *agent.Service
	conversation agent.Conversation
	template     project.Template
	profile      string
}

func newAgentTemplateInitializationFixture(t *testing.T, withFiles bool) *agentTemplateInitializationFixture {
	t.Helper()
	u := newUploadFixture(t)
	configureStorageTargets(u)
	f, ctx := u.f, context.Background()
	exec := func(query string, args ...any) {
		t.Helper()
		if _, err := f.owner.Exec(ctx, query, args...); err != nil {
			t.Fatal(err)
		}
	}
	for _, role := range []string{"agent_user", "agent_plan_operator"} {
		exec("INSERT INTO role_bindings(id,org_id,user_id,role_id,scope_type) SELECT $1,$2,$3,id,'org' FROM roles WHERE org_id=$2 AND key=$4", core.NewID(), f.org, f.alice, role)
	}
	exec("UPDATE sessions SET mfa_verified_at=clock_timestamp() WHERE org_id=$1 AND user_id=$2 AND revoked_at IS NULL", f.org, f.alice)
	for _, level := range []string{"internal", "project_restricted"} {
		exec("INSERT INTO classification_policies(id,org_id,level,ai_allowed,policy_version) SELECT $1,$2,$3,true,max(policy_version)+1 FROM classification_policies WHERE org_id=$2 AND level=$3", core.NewID(), f.org, level)
	}
	exec("UPDATE organizations SET authorization_version=authorization_version+1 WHERE id=$1", f.org)
	admin := f.administratorToken()
	schema := project.TemplateSchema{Folders: []string{}, Tasks: []project.TemplateTask{}, Milestones: []project.TemplateMilestone{}}
	if withFiles {
		schema.Files = []project.TemplateFile{{Key: "scope", Folder: "工作资料", Name: "scope.md", MediaType: "text/markdown", Content: "# Fixed reviewed scope\nNo interpolation or model bytes.\n"}}
	}
	r, v := f.request("POST", "/v1/project-templates", admin, core.NewID(), project.TemplateCreate{Key: "agent-literal-" + core.NewID()[:8], Reason: "Synthetic reviewed project initialization", TemplateContent: project.TemplateContent{Name: "Approved fixed template", Schema: schema}}, nil)
	expect(t, r, 201, v)
	template := data[project.Template](t, v)
	r, v = f.request("POST", "/v1/project-templates/"+template.ID+"/publish", admin, core.NewID(), project.TemplateAction{ExpectedVersion: template.Version, ContentHash: template.ContentHash, Reason: "Publish exact fixed bytes"}, nil)
	expect(t, r, 200, v)
	template = data[project.Template](t, v)
	profile := core.NewID()
	exec("INSERT INTO agent_runtime_profiles(id,org_id,skill_id,skill_version,skill_sha256,runtime_version,configuration_sha256,state,max_input_tokens,max_output_tokens,max_tool_calls,timeout_seconds,installed_by,installation_reason) VALUES($1,$2,'project-create','approved-template-fixture',repeat('a',64),$3,repeat('b',64),'active',10000,1000,20,600,$4,'Isolated approved template fixture')", profile, f.org, agentworker.RuntimeVersion, f.admin)
	r, v = f.request("POST", "/v1/conversations", f.aliceToken, core.NewID(), agent.ConversationCreate{Type: "private", Title: "Exact approved template creation", MemberIDs: []string{}}, nil)
	expect(t, r, 201, v)
	from := &contentFixtureCloud{promotionCloud: &promotionCloud{integrityCloud: &integrityCloud{uploadCloudFixture: u.cloud}}, stored: map[string]map[int][]byte{}}
	to := &contentFixtureCloud{promotionCloud: newPromotionCloud(u), stored: map[string]map[int][]byte{}}
	x := &templateInitializationFixture{u: u, admin: admin, source: from, target: to, worker: &project.TemplateFileWorker{Projects: f.api.Projects, Uploads: u.service, Writer: from}}
	return &agentTemplateInitializationFixture{x: x, service: &agent.Service{DB: f.api.DB}, conversation: data[agent.Conversation](t, v), template: template, profile: profile}
}

func (g *agentTemplateInitializationFixture) start(t *testing.T) agent.ExecutionLease {
	t.Helper()
	f, c, ctx := g.x.u.f, g.conversation, context.Background()
	r, v := f.request("POST", "/v1/conversations/"+c.ID+"/runs", f.aliceToken, core.NewID(), agent.RunCreate{ExpectedVersion: c.Version, ContextSecurityVersion: c.ContextSecurityVersion, ProfileID: g.profile, ClientMessageID: core.NewID(), Message: "Create only this exact approved project template."}, nil)
	expect(t, r, 202, v)
	job, err := g.service.Queue().Claim(ctx, []string{agent.ExecutionJobKind}, "agent", "approved.template.fixture", agent.ExecutionLeaseDuration)
	if err != nil || job == nil {
		t.Fatal("execution job missing", err)
	}
	execution, err := g.service.IssueExecution(ctx, *job)
	if err != nil {
		t.Fatal(err)
	}
	lease, err := g.service.LeaseForCredential(ctx, execution.Credential)
	if err != nil {
		t.Fatal(err)
	}
	lease.Job = *job
	if err = g.service.RecordVerifiedConfinement(ctx, lease, execution.Profile.ConfigurationSHA256, strings.Repeat("c", 64), time.Now().Add(time.Minute)); err != nil {
		t.Fatal(err)
	}
	if err = g.service.StartExecution(ctx, lease); err != nil {
		t.Fatal(err)
	}
	return lease
}

func (g *agentTemplateInitializationFixture) tool(t *testing.T, lease agent.ExecutionLease, key, name string, input any) (agent.Plan, error) {
	t.Helper()
	raw, _ := json.Marshal(input)
	output, err := g.service.ExecutionTool(context.Background(), lease, key, name, raw)
	if err != nil {
		return agent.Plan{}, err
	}
	var result struct{ Content agent.Plan }
	if err = json.Unmarshal(output, &result); err != nil {
		t.Fatal(err)
	}
	return result.Content, nil
}

func (g *agentTemplateInitializationFixture) approve(t *testing.T, p agent.Plan) agent.Plan {
	t.Helper()
	f := g.x.u.f
	r, v := f.request("POST", "/v1/plans/"+p.ID+"/approve", f.aliceToken, core.NewID(), agent.PlanAction{ExpectedVersion: p.Version, PlanHash: p.PlanHash, Reason: "Human approves exact template files"}, nil)
	expect(t, r, 200, v)
	return data[agent.Plan](t, v)
}

func agentTemplateCommit(p agent.Plan) map[string]any {
	return map[string]any{"plan_id": p.ID, "expected_version": p.Version, "plan_hash": p.PlanHash, "reason": "Consume exact human approval"}
}

func (g *agentTemplateInitializationFixture) propose(t *testing.T, l agent.ExecutionLease) agent.Plan {
	t.Helper()
	p, err := g.tool(t, l, "fixed-proposal", "propose_project", map[string]any{"project": project.Create{Name: "Approved literal project " + core.NewID(), Scope: "Exact fixed initialization", Type: "general", OwnerID: g.x.u.f.alice, Classification: "internal", TemplateID: &g.template.ID}, "reason": "Synthetic fixed project proposal"})
	if err != nil {
		t.Fatal(err)
	}
	return p
}

func (g *agentTemplateInitializationFixture) pendingBetweenTurns(t *testing.T, lease agent.ExecutionLease, p agent.Plan) {
	t.Helper()
	if err := g.service.CompleteExecution(context.Background(), lease, agent.ProposedResult{Status: "pending", Summary: "The exact project intent awaits your approval.", ResourceRefs: []agent.ResultReference{{Type: "agent_plan", ID: p.ID}}, SourceRefs: []agent.ResultReference{{Type: "agent_plan", ID: p.ID}}, OperationIDs: []string{}, MissingFields: []string{}, NextAction: "Approve the exact plan."}, agent.ExecutionUsage{}); err != nil {
		t.Fatal(err)
	}
}

func (g *agentTemplateInitializationFixture) assertAttempt(t *testing.T, p agent.Plan, attempt int, actor core.Actor) {
	t.Helper()
	f := g.x.u.f
	var session, channel, user string
	var userVersion, orgVersion int64
	err := f.owner.QueryRow(context.Background(), "SELECT a.session_id,a.source_channel,a.actor_id,a.actor_auth_version,a.org_auth_version FROM project_template_file_attempts a JOIN project_template_files i ON i.org_id=a.org_id AND i.id=a.item_id WHERE i.org_id=$1 AND i.project_id=$2 AND a.attempt=$3", f.org, *p.ProjectID, attempt).Scan(&session, &channel, &user, &userVersion, &orgVersion)
	if err != nil || session != actor.SessionID || channel != actor.Channel || user != actor.UserID || userVersion != actor.AuthVersion || orgVersion != actor.OrgAuthVersion {
		t.Fatal("attempt did not bind exact human authority", session, channel, err)
	}
}

func TestAgentProjectTemplateInitialization(t *testing.T) {
	ctx := context.Background()
	t.Run("later run uses exact approving session and device while project audit retains AI run", func(t *testing.T) {
		g := newAgentTemplateInitializationFixture(t, true)
		f := g.x.u.f
		first := g.start(t)
		p := g.propose(t, first)
		g.pendingBetweenTurns(t, first, p)
		// Deliberately approve from another device and execute from the original
		// android session. The attempt must use the approving device, not the run.
		androidToken := f.aliceToken
		f.aliceToken = memberMFAToken(f, "alice", "wechat")
		approver, err := f.api.Identity.Authenticate(ctx, f.aliceToken)
		if err != nil {
			t.Fatal(err)
		}
		p = g.approve(t, p)
		f.aliceToken = androidToken
		lease := g.start(t)
		if lease.RunID == first.RunID {
			t.Fatal("fixture did not create a later run")
		}
		created, err := g.tool(t, lease, "create-fixed", "create_project", agentTemplateCommit(p))
		if err != nil || created.ProjectID == nil || created.OperationID == nil || created.State != "committed" {
			t.Fatal("approved files creation failed", err)
		}
		g.assertAttempt(t, created, 1, approver)
		r, v := f.request("GET", "/v1/projects/"+*created.ProjectID, androidToken, "", nil, nil)
		expect(t, r, 200, v)
		g.x.p = data[project.Project](t, v)
		initial := g.x.view(t, androidToken)
		if g.x.p.InitializationState != "pending" || initial.State != "pending" || len(initial.Items) != 1 || initial.Items[0].FileID != nil {
			t.Fatal("queued files falsely complete", initial)
		}
		var run, channel string
		var session *string
		if err = f.owner.QueryRow(ctx, "SELECT run_id,channel,session_id FROM audit_events WHERE org_id=$1 AND action='project.created' AND resource_id=$2", f.org, *created.ProjectID).Scan(&run, &channel, &session); err != nil || run != lease.RunID || channel != "android" || session != nil {
			t.Fatal("project audit lost AI execution provenance", run, channel, err)
		}
		// Once committed, revoking the approving login does not retract the old
		// project or receipt. A new tool key reconciles, never initializes again.
		if _, err = f.owner.Exec(ctx, "UPDATE sessions SET revoked_at=clock_timestamp() WHERE org_id=$1 AND id=$2", f.org, approver.SessionID); err != nil {
			t.Fatal(err)
		}
		replayed, err := g.tool(t, lease, "reconcile-fixed", "create_project", agentTemplateCommit(p))
		if err != nil || replayed.ProjectID == nil || replayed.OperationID == nil || *replayed.ProjectID != *created.ProjectID || *replayed.OperationID != *created.OperationID {
			t.Fatal("committed replay retracted prior business", err)
		}
	})
	t.Run("public payload and Actor cannot inject approved initialization provenance", func(t *testing.T) {
		g := newAgentTemplateInitializationFixture(t, true)
		f := g.x.u.f
		r, v := f.request("POST", "/v1/projects", f.aliceToken, core.NewID(), map[string]any{"name": "Injected provenance", "owner_id": f.alice, "classification": "internal", "template_id": g.template.ID, "plan_id": core.NewID(), "plan_hash": strings.Repeat("a", 64), "approved_session_id": core.NewID()}, nil)
		expect(t, r, 422, v)
		actor, err := f.api.Identity.Authenticate(ctx, f.aliceToken)
		if err != nil {
			t.Fatal(err)
		}
		actor.RunID = core.NewID()
		input := project.Create{Name: "Forged execution Actor", Type: "general", OwnerID: f.alice, Classification: "internal", TemplateID: &g.template.ID}
		body, _ := json.Marshal(input)
		_, err = f.api.Projects.Create(ctx, core.Command{Actor: actor, RequestID: core.NewID(), Route: "/v1/projects", Key: core.NewID(), Body: body}, input)
		if core.PublicError(err).Code != "FORBIDDEN" {
			t.Fatal("ordinary Create borrowed public Actor session", err)
		}
	})
	t.Run("logged out approving session cannot borrow new login and denial is atomic", func(t *testing.T) {
		g := newAgentTemplateInitializationFixture(t, true)
		f := g.x.u.f
		lease := g.start(t)
		p := g.approve(t, g.propose(t, lease))
		r, v := f.request("POST", "/v1/auth/logout", f.aliceToken, core.NewID(), map[string]any{}, nil)
		expect(t, r, 200, v)
		f.aliceToken = memberMFAToken(f, "alice", "android")
		if _, err := f.api.Identity.Authenticate(ctx, f.aliceToken); err != nil {
			t.Fatal("new login is not active", err)
		}
		_, err := g.tool(t, lease, "deny-old-approval", "create_project", agentTemplateCommit(p))
		if core.PublicError(err).Code != "AUTHORIZATION_CHANGED" {
			t.Fatal("new login revived old approval", err)
		}
		var projects, files, attempts, receipts, operations int
		err = f.owner.QueryRow(ctx, "SELECT (SELECT count(*) FROM projects WHERE org_id=$1 AND name=$2),(SELECT count(*) FROM project_template_files WHERE org_id=$1),(SELECT count(*) FROM project_template_file_attempts WHERE org_id=$1),(SELECT count(*) FROM agent_tool_receipts WHERE run_id=$3 AND invocation_key='deny-old-approval'),(SELECT count(*) FROM idempotency_records WHERE org_id=$1 AND idempotency_key=$4)", f.org, p.Project.Name, lease.RunID, "agent-plan:"+p.ID).Scan(&projects, &files, &attempts, &receipts, &operations)
		if err != nil || projects+files+attempts+receipts+operations != 0 {
			t.Fatal("denied creation left partial writes", projects, files, attempts, receipts, operations, err)
		}
	})
	t.Run("worker stops original approval session and new MFA retry uses distinct attempt and upload", func(t *testing.T) {
		g := newAgentTemplateInitializationFixture(t, true)
		f := g.x.u.f
		lease := g.start(t)
		p := g.approve(t, g.propose(t, lease))
		original, err := f.api.Identity.Authenticate(ctx, f.aliceToken)
		if err != nil {
			t.Fatal(err)
		}
		p, err = g.tool(t, lease, "worker-fixed", "create_project", agentTemplateCommit(p))
		if err != nil || p.ProjectID == nil {
			t.Fatal(err)
		}
		g.x.p.ID = *p.ProjectID
		g.x.step(t, false)
		before := g.x.view(t, f.aliceToken)
		oldUpload := *before.Items[0].UploadID
		r, v := f.request("POST", "/v1/auth/logout", f.aliceToken, core.NewID(), map[string]any{}, nil)
		expect(t, r, 200, v)
		f.aliceToken = memberMFAToken(f, "alice", "android")
		current, err := f.api.Identity.Authenticate(ctx, f.aliceToken)
		if err != nil {
			t.Fatal(err)
		}
		g.x.step(t, true)
		failed := g.x.view(t, f.aliceToken)
		if failed.Items[0].State != "needs_reauthorization" || failed.Items[0].FileID != nil {
			t.Fatal("original approval continued after logout", failed)
		}
		input := project.InitializationRetry{ExpectedVersion: failed.Version, BasisHash: failed.BasisHash, Reason: "Review fixed manifest and authorize current MFA session"}
		if _, err = f.owner.Exec(ctx, "UPDATE sessions SET mfa_verified_at=clock_timestamp()-interval '11 minutes' WHERE org_id=$1 AND id=$2", f.org, current.SessionID); err != nil {
			t.Fatal(err)
		}
		r, v = f.request("POST", "/v1/projects/"+*p.ProjectID+"/initialization/retry", f.aliceToken, core.NewID(), input, nil)
		expect(t, r, 403, v)
		if _, err = f.owner.Exec(ctx, "UPDATE sessions SET mfa_verified_at=clock_timestamp() WHERE org_id=$1 AND id=$2", f.org, current.SessionID); err != nil {
			t.Fatal(err)
		}
		r, v = f.request("POST", "/v1/projects/"+*p.ProjectID+"/initialization/retry", f.aliceToken, core.NewID(), input, nil)
		expect(t, r, 202, v)
		g.assertAttempt(t, p, 1, original)
		g.assertAttempt(t, p, 2, current)
		g.x.step(t, false)
		after := g.x.view(t, f.aliceToken)
		if after.Items[0].SHA256 != before.Items[0].SHA256 || after.Items[0].UploadID == nil || *after.Items[0].UploadID == oldUpload || current.SessionID == original.SessionID {
			t.Fatal("retry reused old upload or authority", after)
		}
	})
	t.Run("manual plan commit uses its own current human session instead of old approval", func(t *testing.T) {
		g := newAgentTemplateInitializationFixture(t, true)
		f := g.x.u.f
		lease := g.start(t)
		p := g.approve(t, g.propose(t, lease))
		r, v := f.request("POST", "/v1/auth/logout", f.aliceToken, core.NewID(), map[string]any{}, nil)
		expect(t, r, 200, v)
		f.aliceToken = memberMFAToken(f, "alice", "android")
		current, err := f.api.Identity.Authenticate(ctx, f.aliceToken)
		if err != nil {
			t.Fatal(err)
		}
		r, v = f.request("POST", "/v1/plans/"+p.ID+"/commit", f.aliceToken, core.NewID(), agent.PlanAction{ExpectedVersion: p.Version, PlanHash: p.PlanHash, Reason: "Current human commits the reviewed plan"}, nil)
		expect(t, r, 200, v)
		p = data[agent.Plan](t, v)
		if p.ProjectID == nil {
			t.Fatal("manual commit missing project")
		}
		g.assertAttempt(t, p, 1, current)
	})
	t.Run("legacy no files model approval survives original logout without invented attempts", func(t *testing.T) {
		g := newAgentTemplateInitializationFixture(t, false)
		f := g.x.u.f
		lease := g.start(t)
		p := g.approve(t, g.propose(t, lease))
		r, v := f.request("POST", "/v1/auth/logout", f.aliceToken, core.NewID(), map[string]any{}, nil)
		expect(t, r, 200, v)
		p, err := g.tool(t, lease, "legacy-no-files", "create_project", agentTemplateCommit(p))
		if err != nil || p.ProjectID == nil {
			t.Fatal("legacy model behavior changed", err)
		}
		var state string
		var attempts int
		if err = f.owner.QueryRow(ctx, "SELECT initialization_state,(SELECT count(*) FROM project_template_file_attempts WHERE org_id=$1) FROM projects WHERE org_id=$1 AND id=$2", f.org, *p.ProjectID).Scan(&state, &attempts); err != nil || state != "complete" || attempts != 0 {
			t.Fatal("legacy invented file authorization", state, attempts, err)
		}
	})
}
