package project

import (
	"context"
	"encoding/json"
	"fmt"
	"strconv"
	"time"

	"copypaste.hk/platform/internal/authz"
	"copypaste.hk/platform/internal/core"
	"copypaste.hk/platform/internal/files"
	"copypaste.hk/platform/internal/identity"
	"copypaste.hk/platform/internal/jobqueue"
	"copypaste.hk/platform/internal/platform"
	"github.com/jackc/pgx/v5"
)

func requireInitializationComplete(ctx context.Context, db platform.DBTX, org, id string) error {
	var incomplete bool
	if err := db.QueryRow(ctx, "SELECT EXISTS(SELECT 1 FROM project_initializations WHERE org_id=$1 AND project_id=$2 AND state<>'complete')", org, id).Scan(&incomplete); err != nil {
		return err
	}
	if incomplete {
		return core.Fail(422, "INITIALIZATION_INCOMPLETE", "已选模板文件仍待补齐；请在项目初始化中核对固定清单、扫描结果并完成或人工重试后结项")
	}
	return nil
}
func initializationHash(v Initialization) string {
	v.BasisHash = ""
	v.CanRetry = false
	raw, _ := json.Marshal(v)
	canonical, _ := core.CanonicalJSON(raw)
	return core.Digest(canonical)
}
func initializationView(ctx context.Context, db platform.DBTX, org, id string) (Initialization, error) {
	out := Initialization{ProjectID: id, Version: 1, State: "complete", Items: []InitializationItem{}}
	err := db.QueryRow(ctx, "SELECT version,state FROM project_initializations WHERE org_id=$1 AND project_id=$2", org, id).Scan(&out.Version, &out.State)
	if err == pgx.ErrNoRows {
		out.BasisHash = initializationHash(out)
		return out, nil
	}
	if err != nil {
		return out, err
	}
	rows, err := db.Query(ctx, `SELECT f.id,f.key,f.folder_id,f.name,f.media_type,f.size_bytes::text,f.sha256,f.state,f.error_code,a.upload_id,f.file_id,f.file_version_id,
 f.content,f.folder_version,f.classification,f.current_attempt_id FROM project_template_files f
 JOIN project_template_file_attempts a ON a.org_id=f.org_id AND a.id=f.current_attempt_id
 WHERE f.org_id=$1 AND f.project_id=$2 ORDER BY f.ordinal`, org, id)
	if err != nil {
		return out, err
	}
	defer rows.Close()
	for rows.Next() {
		var i InitializationItem
		if err = rows.Scan(&i.ID, &i.Key, &i.FolderID, &i.Name, &i.MediaType, &i.SizeBytes, &i.SHA256, &i.State, &i.ErrorCode, &i.UploadID, &i.FileID, &i.FileVersionID, &i.content, &i.folderVersion, &i.classification, &i.attemptID); err != nil {
			return out, err
		}
		out.Items = append(out.Items, i)
	}
	if err = rows.Err(); err != nil {
		return out, err
	}
	out.BasisHash = initializationHash(out)
	return out, nil
}
func initializationTargets(ctx context.Context, db platform.DBTX, a core.Actor, p Project, v Initialization, write bool) error {
	if write {
		if err := projectWritable(p); err != nil {
			return err
		}
		if err := authz.Require(ctx, db, a, "project.update", resource(p)); err != nil {
			return err
		}
	}
	for _, i := range v.Items {
		if err := files.ProjectTemplateTarget(ctx, db, a, p.ID, i.FolderID, i.folderVersion, i.classification, write && i.State != "complete"); err != nil {
			return err
		}
		if i.FileID != nil {
			if err := files.ProjectTemplateResultRead(ctx, db, a, *i.FileID); err != nil {
				return err
			}
		}
	}
	return nil
}
func (s *Service) Initialization(ctx context.Context, a core.Actor, id string) (Initialization, error) {
	tx, err := identity.BeginInteractiveRead(ctx, s.DB, a)
	if err != nil {
		return Initialization{}, err
	}
	defer tx.Rollback(ctx)
	p, err := getProject(ctx, tx, a.OrgID, id, true)
	if err != nil {
		return Initialization{}, err
	}
	if err = authz.Require(ctx, tx, a, "project.read", resource(p)); err != nil {
		return Initialization{}, err
	}
	out, err := initializationView(ctx, tx, a.OrgID, id)
	if err != nil {
		return out, err
	}
	if err = initializationTargets(ctx, tx, a, p, out, false); err != nil {
		return Initialization{}, err
	}
	hasFailed := false
	for _, i := range out.Items {
		hasFailed = hasFailed || i.State == "failed" || i.State == "needs_reauthorization"
	}
	out.CanRetry = hasFailed && initializationTargets(ctx, tx, a, p, out, true) == nil
	return out, nil
}
func initializationEvent(ctx context.Context, tx pgx.Tx, org, id, kind, reason string, actor, job, errorCode *string, bump bool) (Initialization, error) {
	if bump {
		_, err := tx.Exec(ctx, `UPDATE project_initializations h SET version=version+1,state=(SELECT CASE WHEN bool_and(state='complete') THEN 'complete'
   WHEN bool_or(state IN('failed','needs_reauthorization')) THEN 'partial_failed' ELSE 'pending' END FROM project_template_files WHERE org_id=h.org_id AND project_id=h.project_id),updated_at=clock_timestamp()
   WHERE h.org_id=$1 AND h.project_id=$2`, org, id)
		if err != nil {
			return Initialization{}, err
		}
	}
	_, err := tx.Exec(ctx, `UPDATE projects p SET initialization_state=h.state FROM project_initializations h WHERE p.org_id=h.org_id AND p.id=h.project_id AND h.org_id=$1 AND h.project_id=$2`, org, id)
	if err != nil {
		return Initialization{}, err
	}
	out, err := initializationView(ctx, tx, org, id)
	if err != nil {
		return out, err
	}
	raw, _ := json.Marshal(out)
	if out.State == "complete" && kind == "progress" {
		kind = "completed"
	}
	_, err = tx.Exec(ctx, `INSERT INTO project_initialization_events(id,org_id,project_id,version,kind,actor_id,job_id,reason,error_code,snapshot) VALUES($1,$2,$3,$4,$5,$6,$7,$8,$9,$10)`, core.NewID(), org, id, out.Version, kind, actor, job, reason, errorCode, raw)
	return out, err
}
func enqueueTemplateFile(ctx context.Context, tx pgx.Tx, org, id string, step int64, delay time.Duration) (string, error) {
	payload, _ := json.Marshal(templateFileJob{AttemptID: id, Step: step})
	job, _, err := (jobqueue.Queue{}).Enqueue(ctx, tx, jobqueue.Input{OrgID: org, Kind: TemplateFileJobKinds[0], Lane: TemplateFileLane, DedupKey: fmt.Sprintf("project-template/%s/%d", id, step), PayloadVersion: 1, Payload: payload, MaxAttempts: 4})
	if err != nil {
		return "", err
	}
	if delay > 0 {
		if _, err = tx.Exec(ctx, "UPDATE jobs SET available_at=clock_timestamp()+($2::int*interval '1 second') WHERE id=$1", job, int(delay/time.Second)); err != nil {
			return "", err
		}
	}
	_, err = tx.Exec(ctx, "UPDATE project_template_file_attempts SET job_id=$3,step=$4,updated_at=clock_timestamp() WHERE org_id=$1 AND id=$2", org, id, job, step)
	return job, err
}
func newTemplateAttempt(ctx context.Context, tx pgx.Tx, a core.Actor, item string, number int) (string, error) {
	id := core.NewID()
	_, err := tx.Exec(ctx, `INSERT INTO project_template_file_attempts(id,org_id,item_id,attempt,actor_id,session_id,source_channel,actor_auth_version,org_auth_version,state,expires_at,created_at)
 VALUES($1,$2,$3,$4,$5,$6,$7,$8,$9,'pending',statement_timestamp()+interval '48 hours',statement_timestamp())`, id, a.OrgID, item, number, a.UserID, a.SessionID, a.Channel, a.AuthVersion, a.OrgAuthVersion)
	if err != nil {
		return "", err
	}
	_, err = tx.Exec(ctx, "UPDATE project_template_files SET current_attempt_id=$3,state='pending',error_code=NULL,updated_at=clock_timestamp() WHERE org_id=$1 AND id=$2", a.OrgID, item, id)
	if err != nil {
		return "", err
	}
	_, err = enqueueTemplateFile(ctx, tx, a.OrgID, id, 1, 0)
	return id, err
}
func (s *Service) initializeTemplateFiles(ctx context.Context, tx pgx.Tx, a core.Actor, id, rootID, classification string, t Template, approved *approvedPlanInitialization) error {
	if len(t.Schema.Files) == 0 {
		return nil
	}
	// Only the fixed-file attempt borrows the exact approving human session.
	// Project permissions, command receipts and audit keep the execution Actor.
	attemptActor := a
	if approved != nil {
		var err error
		attemptActor, err = approved.authorizingActor(ctx, tx, a, t)
		if err != nil {
			return err
		}
	}
	if err := identity.RequireInteractiveSession(ctx, tx, attemptActor, false); err != nil {
		return err
	}
	_, err := tx.Exec(ctx, `INSERT INTO project_initializations(org_id,project_id,template_id,template_revision,template_hash,state) VALUES($1,$2,$3,$4,$5,'pending')`, a.OrgID, id, t.ID, t.Revision, t.ContentHash)
	if err != nil {
		return err
	}
	for index, f := range t.Schema.Files {
		folderID := rootID
		var folderVersion int64
		if f.Folder != "" {
			key, _ := core.StorageNameKey(f.Folder)
			err = tx.QueryRow(ctx, "SELECT id,version FROM folders WHERE org_id=$1 AND project_id=$2 AND parent_id=$3 AND name_key=$4 AND state='active'", a.OrgID, id, rootID, key).Scan(&folderID, &folderVersion)
		} else {
			err = tx.QueryRow(ctx, "SELECT version FROM folders WHERE org_id=$1 AND id=$2", a.OrgID, rootID).Scan(&folderVersion)
		}
		if err != nil {
			return err
		}
		item := core.NewID()
		key, _ := core.StorageNameKey(f.Name)
		_, err = tx.Exec(ctx, `INSERT INTO project_template_files(id,org_id,project_id,ordinal,key,folder_id,folder_version,name,name_key,media_type,content,size_bytes,sha256,classification,state)
  VALUES($1,$2,$3,$4,$5,$6,$7,$8,$9,$10,$11,$12,$13,$14,'pending')`, item, a.OrgID, id, index+1, f.Key, folderID, folderVersion, f.Name, key, f.MediaType, f.Content, len(f.Content), core.Digest([]byte(f.Content)), classification)
		if err != nil {
			return err
		}
		if _, err = newTemplateAttempt(ctx, tx, attemptActor, item, 1); err != nil {
			return err
		}
	}
	_, err = initializationEvent(ctx, tx, a.OrgID, id, "created", "Selected fixed literal template files", &a.UserID, nil, nil, false)
	return err
}
func (s *Service) RetryInitialization(ctx context.Context, c core.Command, id string, in InitializationRetry) (core.Result, error) {
	if core.RequireVersion(in.ExpectedVersion) != nil || len(in.BasisHash) != 64 || core.Name(in.Reason) != nil {
		return core.Result{}, core.Invalid("initialization", "请核对准确初始化版本、摘要和重试原因")
	}
	var p Project
	return s.Commands.Do(ctx, c, func(tx pgx.Tx) error {
		if err := identity.RequireInteractiveSession(ctx, tx, c.Actor, true); err != nil {
			return err
		}
		var err error
		p, err = getProject(ctx, tx, c.Actor.OrgID, id, true)
		if err != nil {
			return err
		}
		if err = authz.Require(ctx, tx, c.Actor, "project.read", resource(p)); err != nil {
			return err
		}
		v, err := initializationView(ctx, tx, c.Actor.OrgID, id)
		if err != nil {
			return err
		}
		return initializationTargets(ctx, tx, c.Actor, p, v, true)
	}, func(tx pgx.Tx) (core.Result, error) {
		v, err := initializationView(ctx, tx, c.Actor.OrgID, id)
		if err != nil {
			return core.Result{}, err
		}
		if v.Version != in.ExpectedVersion || v.BasisHash != in.BasisHash {
			return core.Result{}, core.Fail(409, "INITIALIZATION_CHANGED", "初始化依据已变化，请重新核对；不会自动替换固定文件")
		}
		count := 0
		for _, i := range v.Items {
			if i.State != "failed" && i.State != "needs_reauthorization" {
				continue
			}
			var number int
			if err = tx.QueryRow(ctx, "SELECT coalesce(max(attempt),0)+1 FROM project_template_file_attempts WHERE org_id=$1 AND item_id=$2", c.Actor.OrgID, i.ID).Scan(&number); err != nil {
				return core.Result{}, err
			}
			if number > 100 {
				return core.Result{}, core.Fail(422, "TEMPLATE_RETRY_LIMIT", "此固定文件已达到人工重试上限，请由管理员核查原证据")
			}
			// The old attempt and upload remain terminal, never recycled by a new login.
			if _, err = newTemplateAttempt(ctx, tx, c.Actor, i.ID, number); err != nil {
				return core.Result{}, err
			}
			count++
		}
		if count == 0 {
			return core.Result{}, core.Fail(409, "INITIALIZATION_NOT_RETRYABLE", "当前没有需要人工重试的模板文件")
		}
		out, err := initializationEvent(ctx, tx, c.Actor.OrgID, id, "retried", in.Reason, &c.Actor.UserID, nil, nil, true)
		if err != nil {
			return core.Result{}, err
		}
		out.CanRetry = false
		return core.Result{Status: 202, Data: out, Event: core.Event{Type: "project.initialization.retried", ResourceType: "project", ResourceID: id, Version: p.Version, Payload: map[string]any{"reason": in.Reason, "initialization_version": out.Version, "basis_hash": out.BasisHash}}}, nil
	})
}
func (s *Service) InitializationHistory(ctx context.Context, a core.Actor, id string, f Filter) (core.Page[InitializationEvent], error) {
	out := core.Page[InitializationEvent]{Items: []InitializationEvent{}}
	tx, err := identity.BeginInteractiveRead(ctx, s.DB, a)
	if err != nil {
		return out, err
	}
	defer tx.Rollback(ctx)
	p, err := getProject(ctx, tx, a.OrgID, id, true)
	if err != nil {
		return out, err
	}
	if err = authz.Require(ctx, tx, a, "project.read", resource(p)); err != nil {
		return out, err
	}
	current, err := initializationView(ctx, tx, a.OrgID, id)
	if err != nil {
		return out, err
	}
	if err = initializationTargets(ctx, tx, a, p, current, false); err != nil {
		return out, err
	}
	if f.Limit < 1 || f.Limit > 100 {
		f.Limit = 20
	}
	binding := core.CursorBinding(a, "project-initialization-history", a.SessionID, id, strconv.FormatInt(current.Version, 10))
	var before *time.Time
	var beforeID *string
	if f.Cursor != "" {
		c, e := s.Pager.Decode(f.Cursor, binding)
		if e != nil {
			return out, e
		}
		before = &c.UpdatedAt
		beforeID = &c.ID
	}
	rows, err := tx.Query(ctx, `SELECT id,project_id,version,kind,actor_id,reason,error_code,snapshot,created_at FROM project_initialization_events WHERE org_id=$1 AND project_id=$2
 AND ($3::timestamptz IS NULL OR (created_at,id)<($3,$4::uuid)) ORDER BY created_at DESC,id DESC LIMIT $5`, a.OrgID, id, before, beforeID, f.Limit+1)
	if err != nil {
		return out, err
	}
	defer rows.Close()
	for rows.Next() {
		var e InitializationEvent
		var raw []byte
		if err = rows.Scan(&e.ID, &e.ProjectID, &e.Version, &e.Kind, &e.ActorID, &e.Reason, &e.ErrorCode, &raw, &e.CreatedAt); err != nil {
			return out, err
		}
		if err = json.Unmarshal(raw, &e.Snapshot); err != nil {
			return out, err
		}
		out.Items = append(out.Items, e)
	}
	if err = rows.Err(); err != nil {
		return out, err
	}
	if len(out.Items) > f.Limit {
		out.Items = out.Items[:f.Limit]
		last := out.Items[f.Limit-1]
		cursor := s.Pager.Encode(platform.Cursor{ID: last.ID, UpdatedAt: last.CreatedAt, Binding: binding})
		out.NextCursor = &cursor
	}
	return out, nil
}
