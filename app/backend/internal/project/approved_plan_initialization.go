package project

import (
	"bytes"
	"context"
	"encoding/hex"
	"encoding/json"

	"copypaste.hk/platform/internal/core"
	"github.com/jackc/pgx/v5"
)

// approvedPlanInitialization is never part of Create, Actor or an HTTP payload.
// Only CreateFromApprovedPlan constructs it, for this exact command and Tx.
type approvedPlanInitialization struct {
	tx               pgx.Tx
	actor            core.Actor
	planID, planHash string
	payload          []byte
}

func approvedPlanPayload(c core.Command, input Create, planID, planHash string) ([]byte, error) {
	if !core.ValidID(c.Actor.RunID) || !core.ValidID(planID) || len(planHash) != 64 || c.Route != "/internal/agent-plans/project.create" || c.Key != "agent-plan:"+planID {
		return nil, core.Forbidden()
	}
	if _, err := hex.DecodeString(planHash); err != nil {
		return nil, core.Forbidden()
	}
	payload, err := json.Marshal(input)
	if err != nil {
		return nil, err
	}
	if !bytes.Equal(c.Body, payload) {
		return nil, core.Forbidden()
	}
	return payload, nil
}

// CreateFromApprovedPlan composes only with the trusted plan coordinator's Tx.
// It does not change the execution Actor used by Create's AI policy or audit.
// With no literal files, legacy model creation keeps its existing behavior.
func (s *Service) CreateFromApprovedPlan(ctx context.Context, c core.Command, input Create, planID, planHash string) (core.Result, error) {
	if s.Commands.Tx == nil {
		return core.Result{}, core.Forbidden()
	}
	payload, err := approvedPlanPayload(c, input, planID, planHash)
	if err != nil {
		return core.Result{}, err
	}
	approved := &approvedPlanInitialization{tx: s.Commands.Tx, actor: c.Actor, planID: planID, planHash: planHash, payload: payload}
	return s.create(ctx, c, input, approved)
}

func (p *approvedPlanInitialization) authorizingActor(ctx context.Context, tx pgx.Tx, a core.Actor, t Template) (core.Actor, error) {
	if p.tx != tx || p.actor != a || a.RunID == "" || t.State != "published" {
		return core.Actor{}, core.Forbidden()
	}
	schema, err := json.Marshal(t.Schema)
	if err != nil {
		return core.Actor{}, err
	}
	canonical, err := core.CanonicalJSON(schema)
	if err != nil {
		return core.Actor{}, err
	}
	snapshot, err := json.Marshal(map[string]any{"id": t.ID, "published_revision": t.Revision, "schema_sha256": core.Digest(canonical)})
	if err != nil {
		return core.Actor{}, err
	}
	// The current execution need not be the proposing run: approval can occur
	// between turns. Bind both to the same exact private conversation instead.
	// The issued lease and its fenced live job must still identify this run.
	var session, device string
	err = tx.QueryRow(ctx, `SELECT e.session_id,s.device_type FROM agent_plans p
 JOIN agent_plan_events e ON e.org_id=p.org_id AND e.plan_id=p.id AND e.version=2 AND e.kind='approved' AND e.plan_hash=p.plan_hash AND e.actor_id=p.actor_id
 JOIN sessions s ON s.org_id=e.org_id AND s.id=e.session_id AND s.user_id=e.actor_id
 JOIN agent_runs r ON r.org_id=p.org_id AND r.id=$4 AND r.actor_id=p.actor_id AND r.conversation_id=p.conversation_id
 JOIN conversations c ON c.org_id=p.org_id AND c.id=p.conversation_id AND c.creator_id=p.actor_id
 JOIN conversation_revisions cr ON cr.org_id=c.org_id AND cr.conversation_id=c.id AND cr.id=c.current_revision_id
 JOIN agent_runtime_profiles rp ON rp.org_id=r.org_id AND rp.id=r.profile_id
 JOIN agent_execution_leases l ON l.org_id=r.org_id AND l.run_id=r.id
 JOIN agent_run_jobs m ON m.org_id=r.org_id AND m.run_id=r.id AND m.job_id=l.job_id
 JOIN jobs j ON j.org_id=l.org_id AND j.id=l.job_id AND j.fencing_token=l.fencing_token AND j.lease_owner=l.lease_owner
 WHERE p.org_id=$1 AND p.id=$2 AND p.plan_hash=$3 AND p.actor_id=$5 AND p.actor_auth_version=$6 AND p.organization_auth_version=$7
 AND p.kind='project.create' AND p.state='approved' AND p.version=2 AND p.expires_at>clock_timestamp()
 AND p.payload=$8::jsonb AND p.payload->>'template_id'=$9 AND p.template_snapshot=$10::jsonb
 AND r.actor_auth_version=p.actor_auth_version AND r.organization_auth_version=p.organization_auth_version AND r.channel=$11
 AND r.conversation_revision_id=p.conversation_revision_id AND r.context_security_version=p.context_security_version
 AND r.state='running' AND r.cancel_requested_at IS NULL AND r.expires_at>clock_timestamp()
 AND c.type='private' AND c.project_id IS NULL AND cr.state='active' AND c.current_revision_id=p.conversation_revision_id AND cr.context_security_version=p.context_security_version
 AND rp.skill_id='project-create' AND rp.state='active' AND agent_profile_release_enabled(rp.org_id,rp.id)
 AND l.expires_at>clock_timestamp() AND j.state='running' AND j.lease_until>clock_timestamp()
 AND j.kind='agent.execute.v1' AND j.lane='agent' AND j.attempt=1 AND j.max_attempts=1
 FOR SHARE OF p,s,r,c,j`, a.OrgID, p.planID, p.planHash, a.RunID, a.UserID, a.AuthVersion, a.OrgAuthVersion, p.payload, t.ID, snapshot, a.Channel).Scan(&session, &device)
	if err == pgx.ErrNoRows {
		return core.Actor{}, core.Forbidden()
	}
	if err != nil {
		return core.Actor{}, err
	}
	// Deliberately construct a separate, minimal human-authorizing Actor. The
	// caller still owns its original RunID, channel and empty execution session.
	// initializeTemplateFiles retains RequireInteractiveSession on this exact
	// event session: another active login must never revive a revoked approval.
	return core.Actor{OrgID: a.OrgID, UserID: a.UserID, SessionID: session, Channel: device, AuthVersion: a.AuthVersion, OrgAuthVersion: a.OrgAuthVersion}, nil
}
