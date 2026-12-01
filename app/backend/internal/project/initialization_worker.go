package project

import (
	"bytes"
	"context"
	"encoding/json"
	"io"
	"strconv"
	"strings"
	"time"

	"copypaste.hk/platform/internal/authz"
	"copypaste.hk/platform/internal/core"
	"copypaste.hk/platform/internal/files"
	"copypaste.hk/platform/internal/identity"
	"copypaste.hk/platform/internal/jobqueue"
	"copypaste.hk/platform/internal/objectstore"
	"github.com/jackc/pgx/v5"
)

const TemplateFileLane = "project.templates"

var TemplateFileJobKinds = []string{"project.template.file.v1"}

type TemplatePartWriter interface {
	WritePart(context.Context, objectstore.Multipart, int, io.Reader, int64) (objectstore.Part, error)
}
type TemplateFileWorker struct {
	Projects *Service
	Uploads  *files.UploadService
	Writer   TemplatePartWriter
}
type templateFileJob struct {
	AttemptID string `json:"attempt_id"`
	Step      int64  `json:"step"`
}
type templateAttempt struct {
	id, projectID, state, itemState, current string
	actor                                    core.Actor
	expires                                  time.Time
	step                                     int64
	upload                                   *string
	item                                     InitializationItem
}

func decodeTemplateFileJob(j jobqueue.Job) (templateFileJob, error) {
	var in templateFileJob
	d := json.NewDecoder(bytes.NewReader(j.Payload))
	d.DisallowUnknownFields()
	err := d.Decode(&in)
	if err != nil || d.Decode(new(any)) != io.EOF || j.PayloadVersion != 1 || j.Kind != TemplateFileJobKinds[0] || j.Lane != TemplateFileLane || !core.ValidID(in.AttemptID) || in.Step < 1 {
		return in, core.Fail(422, "INVALID_JOB_INPUT", "模板文件作业输入无效")
	}
	return in, nil
}
func templateAttemptRecord(ctx context.Context, tx pgx.Tx, org, id string, lock bool) (templateAttempt, error) {
	r := templateAttempt{id: id, actor: core.Actor{OrgID: org}}
	query := `SELECT a.actor_id,a.session_id,a.source_channel,a.actor_auth_version,a.org_auth_version,a.state,a.expires_at,a.step,a.upload_id,
 f.id,f.project_id,f.state,f.current_attempt_id,f.key,f.folder_id,f.folder_version,f.name,f.media_type,f.size_bytes::text,f.sha256,f.content,f.classification
 FROM project_template_file_attempts a JOIN project_template_files f ON f.org_id=a.org_id AND f.id=a.item_id WHERE a.org_id=$1 AND a.id=$2`
	if lock {
		query += " FOR UPDATE OF a,f"
	}
	err := tx.QueryRow(ctx, query, org, id).Scan(&r.actor.UserID, &r.actor.SessionID, &r.actor.Channel, &r.actor.AuthVersion, &r.actor.OrgAuthVersion, &r.state, &r.expires, &r.step, &r.upload,
		&r.item.ID, &r.projectID, &r.itemState, &r.current, &r.item.Key, &r.item.FolderID, &r.item.folderVersion, &r.item.Name, &r.item.MediaType, &r.item.SizeBytes, &r.item.SHA256, &r.item.content, &r.item.classification)
	r.item.State = r.itemState
	return r, err
}
func (w *TemplateFileWorker) transaction(ctx context.Context, j jobqueue.Job, in templateFileJob, authorized bool, fn func(pgx.Tx, templateAttempt) error) error {
	tx, err := w.Projects.DB.Begin(ctx)
	if err != nil {
		return err
	}
	defer tx.Rollback(ctx)
	r, err := templateAttemptRecord(ctx, tx, j.OrgID, in.AttemptID, false)
	if err != nil {
		return err
	}
	var id string
	if err = tx.QueryRow(ctx, "SELECT id FROM organizations WHERE id=$1 FOR SHARE", j.OrgID).Scan(&id); err != nil {
		return err
	}
	if err = tx.QueryRow(ctx, "SELECT id FROM users WHERE org_id=$1 AND id=$2 FOR SHARE", j.OrgID, r.actor.UserID).Scan(&id); err != nil {
		return err
	}
	p, err := getProject(ctx, tx, j.OrgID, r.projectID, true)
	if err != nil {
		return err
	}
	r, err = templateAttemptRecord(ctx, tx, j.OrgID, in.AttemptID, true)
	if err != nil {
		return err
	}
	q := jobqueue.Queue{DB: w.Projects.DB}
	if err = q.CheckInTx(ctx, tx, j); err != nil {
		return err
	}
	if r.current != r.id || r.step != in.Step || r.state == "complete" || r.state == "failed" || r.state == "needs_reauthorization" {
		if err = q.CompleteInTx(ctx, tx, j); err != nil {
			return err
		}
		return tx.Commit(ctx)
	}
	if authorized {
		if !time.Now().Before(r.expires) {
			return core.Fail(410, "TEMPLATE_ATTEMPT_EXPIRED", "原处理窗口已到期，请本人重新授权重试")
		}
		if err = identity.RequireInteractiveSession(ctx, tx, r.actor, false); err != nil {
			return err
		}
		if err = authz.Require(ctx, tx, r.actor, "project.read", resource(p)); err != nil {
			return err
		}
		if err = initializationTargets(ctx, tx, r.actor, p, Initialization{Items: []InitializationItem{r.item}}, true); err != nil {
			return err
		}
	}
	if err = fn(tx, r); err != nil {
		return err
	}
	return tx.Commit(ctx)
}
func templateCommand(a core.Actor, id, action string, body any) core.Command {
	raw, _ := json.Marshal(body)
	return core.Command{Actor: a, RequestID: "project-template/" + id, Route: "/internal/project-template-files/" + action, Key: "project-template:" + id + ":" + action, Body: raw}
}
func (w *TemplateFileWorker) next(ctx context.Context, tx pgx.Tx, j jobqueue.Job, r templateAttempt, changed bool) error {
	if changed {
		if _, err := initializationEvent(ctx, tx, j.OrgID, r.projectID, "progress", "Ordinary upload checkpoint", nil, &j.ID, nil, true); err != nil {
			return err
		}
		if err := w.audit(ctx, tx, j, r.projectID, "progress", nil); err != nil {
			return err
		}
	}
	if _, err := enqueueTemplateFile(ctx, tx, j.OrgID, r.id, r.step+1, 5*time.Second); err != nil {
		return err
	}
	return (jobqueue.Queue{}).CompleteInTx(ctx, tx, j)
}
func (w *TemplateFileWorker) audit(ctx context.Context, tx pgx.Tx, j jobqueue.Job, project, kind string, code *string) error {
	payload, _ := json.Marshal(map[string]any{"project_id": project, "job_id": j.ID, "error_code": code})
	if _, err := tx.Exec(ctx, `INSERT INTO audit_events(id,org_id,channel,request_id,job_id,action,resource_type,resource_id,after_digest,result)
 VALUES($1,$2,'worker',$3,$4,$5,'project',$6,$7,'succeeded')`, core.NewID(), j.OrgID, "job/"+j.ID, j.ID, "project.initialization."+kind, project, core.Digest(payload)); err != nil {
		return err
	}
	_, err := tx.Exec(ctx, `INSERT INTO outbox_events(id,org_id,event_type,aggregate_type,aggregate_id,aggregate_version,payload,request_id)
 SELECT $1,$2,$3,'project',project_id,version,$4,$5 FROM project_initializations WHERE org_id=$2 AND project_id=$6`, core.NewID(), j.OrgID, "project.initialization."+kind, payload, "job/"+j.ID, project)
	return err
}

// Process advances one fixed checkpoint only. It never sets scan=clean or inserts
// files/file_versions itself. All byte identity, scan and promotion authority is
// supplied by the existing ordinary storage workers and Commit command.
func (w *TemplateFileWorker) Process(ctx context.Context, j jobqueue.Job) error {
	in, err := decodeTemplateFileJob(j)
	if err != nil {
		return err
	}
	if w.Projects == nil || w.Uploads == nil || w.Uploads.Files == nil {
		return core.Fail(503, "TEMPLATE_WORKER_UNCONFIGURED", "模板文件处理尚未配置")
	}
	var staged *files.Upload
	var literal string
	var actor core.Actor
	err = w.transaction(ctx, j, in, true, func(tx pgx.Tx, r templateAttempt) error {
		service := w.Uploads.ForProjectTemplates(tx, r.id)
		if r.upload == nil {
			input := files.UploadCreate{FolderID: r.item.FolderID, Name: r.item.Name, SizeBytes: r.item.SizeBytes, MediaType: r.item.MediaType, SourceFingerprint: "source-sha256-v2:" + r.item.SHA256}
			result, err := service.Create(ctx, templateCommand(r.actor, r.id, "create", input), input)
			if err != nil {
				return err
			}
			raw, _ := json.Marshal(result.Data)
			var u files.Upload
			if err = json.Unmarshal(raw, &u); err != nil {
				return err
			}
			if !core.ValidID(u.ID) {
				return core.Fail(500, "TEMPLATE_UPLOAD_RECEIPT_INVALID", "普通上传回执缺少准确标识")
			}
			if _, err = tx.Exec(ctx, "UPDATE project_template_file_attempts SET upload_id=$3,state='processing',updated_at=clock_timestamp() WHERE org_id=$1 AND id=$2", j.OrgID, r.id, u.ID); err != nil {
				return err
			}
			if _, err = tx.Exec(ctx, "UPDATE project_template_files SET state='processing',updated_at=clock_timestamp() WHERE org_id=$1 AND id=$2", j.OrgID, r.item.ID); err != nil {
				return err
			}
			return w.next(ctx, tx, j, r, true)
		}
		u, err := service.Get(ctx, r.actor, *r.upload)
		if err != nil {
			return err
		}
		switch u.State {
		case "created", "finalizing", "verifying", "promoting":
			return w.next(ctx, tx, j, r, false)
		case "uploading":
			if w.Writer == nil {
				return core.Fail(503, "TEMPLATE_WRITER_UNCONFIGURED", "模板文件草稿专用写入身份尚未配置")
			}
			var key, uploadID *string
			if err = tx.QueryRow(ctx, "SELECT draft_key,provider_upload_id FROM upload_sessions WHERE org_id=$1 AND id=$2", j.OrgID, u.ID).Scan(&key, &uploadID); err != nil {
				return err
			}
			if key == nil || uploadID == nil || *uploadID == "" {
				return core.Fail(409, "TEMPLATE_UPLOAD_RECEIPT_INVALID", "普通上传未提供准确分片来源")
			}
			// These opaque values stay private and are rechecked after I/O.
			u.DraftKey = *key
			u.UploadID = uploadID
			staged = &u
			literal = r.item.content
			actor = r.actor
			return nil
		case "ready":
			if u.ScanState != "clean" {
				return core.Fail(422, "TEMPLATE_SCAN_REQUIRED", "模板文件须经准确扫描通过，不能以豁免代替")
			}
			input := files.UploadCommit{ExpectedVersion: u.Version, SHA256: r.item.SHA256}
			result, err := service.Commit(ctx, templateCommand(r.actor, r.id, "commit", input), u.ID, input)
			if err != nil {
				return err
			}
			raw, _ := json.Marshal(result.Data)
			var committed files.CommitResult
			if err = json.Unmarshal(raw, &committed); err != nil {
				return err
			}
			if !committed.Committed || committed.Version.Seq != 1 || committed.Version.BaseVersionID != nil || committed.Version.SHA256 != r.item.SHA256 || committed.Version.ScanState != "clean" {
				return core.Fail(500, "TEMPLATE_UPLOAD_RECEIPT_INVALID", "正式首版本回执与固定模板不符")
			}
			if _, err = tx.Exec(ctx, "UPDATE project_template_file_attempts SET state='complete',updated_at=clock_timestamp() WHERE org_id=$1 AND id=$2", j.OrgID, r.id); err != nil {
				return err
			}
			if _, err = tx.Exec(ctx, "UPDATE project_template_files SET state='complete',error_code=NULL,file_id=$3,file_version_id=$4,updated_at=clock_timestamp() WHERE org_id=$1 AND id=$2", j.OrgID, r.item.ID, committed.File.ID, committed.Version.ID); err != nil {
				return err
			}
			if _, err = initializationEvent(ctx, tx, j.OrgID, r.projectID, "progress", "Exact ordinary clean first version committed", nil, &j.ID, nil, true); err != nil {
				return err
			}
			if err = w.audit(ctx, tx, j, r.projectID, "completed", nil); err != nil {
				return err
			}
			return (jobqueue.Queue{}).CompleteInTx(ctx, tx, j)
		case "blocked":
			return core.Fail(422, "TEMPLATE_SCAN_REQUIRED", "模板文件扫描未通过或尚未支持")
		default:
			return core.Fail(409, "TEMPLATE_UPLOAD_FAILED", "原普通上传已结束或失败，请核对原记录后人工重试")
		}
	})
	if err != nil || staged == nil {
		return err
	}
	u := *staged
	size, _ := strconv.ParseInt(u.SizeBytes, 10, 64)
	if int64(len(literal)) != size || core.Digest([]byte(literal)) != strings.TrimPrefix(u.SourceFingerprint, "source-sha256-v2:") {
		return core.Fail(409, "TEMPLATE_SOURCE_CHANGED", "固定模板字节不一致")
	}
	ioctx, cancel := context.WithTimeout(ctx, 15*time.Second)
	defer cancel()
	part, err := w.Writer.WritePart(ioctx, objectstore.Multipart{Key: u.DraftKey, UploadID: *u.UploadID}, 1, strings.NewReader(literal), size)
	if err != nil {
		return err
	}
	if part.Number != 1 || part.Size != size || part.ETag == "" {
		return core.Fail(502, "TEMPLATE_UPLOAD_RECEIPT_INVALID", "草稿分片回执不一致")
	}
	return w.transaction(ctx, j, in, true, func(tx pgx.Tx, r templateAttempt) error {
		service := w.Uploads.ForProjectTemplates(tx, r.id)
		current, err := service.Get(ctx, actor, u.ID)
		if err != nil {
			return err
		}
		if current.State != "uploading" || current.Version != u.Version || r.upload == nil || *r.upload != u.ID {
			return core.Fail(409, "TEMPLATE_UPLOAD_CHANGED", "写入期间上传依据已变化")
		}
		var key, uploadID string
		if err = tx.QueryRow(ctx, "SELECT draft_key,provider_upload_id FROM upload_sessions WHERE org_id=$1 AND id=$2", j.OrgID, u.ID).Scan(&key, &uploadID); err != nil {
			return err
		}
		if key != u.DraftKey || uploadID != *u.UploadID {
			return core.Fail(409, "TEMPLATE_UPLOAD_CHANGED", "写入期间分片来源已变化")
		}
		input := files.AckParts{ExpectedVersion: u.Version, Parts: []files.AckPart{{PartNumber: 1, ETag: part.ETag, SizeBytes: u.SizeBytes}}}
		if _, err = service.Ack(ctx, templateCommand(r.actor, r.id, "ack", input), u.ID, input); err != nil {
			return err
		}
		acknowledged, err := service.Get(ctx, r.actor, u.ID)
		if err != nil {
			return err
		}
		finalize := files.UploadExpected{ExpectedVersion: acknowledged.Version}
		if _, err = service.Finalize(ctx, templateCommand(r.actor, r.id, "finalize", finalize), u.ID, finalize); err != nil {
			return err
		}
		return w.next(ctx, tx, j, r, true)
	})
}
func needsTemplateAuthorization(code string) bool {
	return code == "AUTHORIZATION_CHANGED" || code == "FORBIDDEN" || code == "RESOURCE_NOT_FOUND" || code == "NOT_FOUND" || code == "TEMPLATE_ATTEMPT_EXPIRED"
}
func (w *TemplateFileWorker) failAttempt(ctx context.Context, tx pgx.Tx, j jobqueue.Job, r templateAttempt, cause error) error {
	code := core.PublicError(cause).Code
	// Keep only a stable allowlisted public code, never cloud text or credentials.
	if len(code) < 2 || len(code) > 80 {
		code = "TEMPLATE_UPLOAD_FAILED"
	}
	state := "failed"
	if needsTemplateAuthorization(code) {
		state = "needs_reauthorization"
	}
	if r.upload != nil {
		if _, err := tx.Exec(ctx, "UPDATE upload_sessions SET state='failed',last_error=$3,version=version+1,updated_at=clock_timestamp() WHERE org_id=$1 AND id=$2 AND state NOT IN('committed','aborted','expired','failed')", j.OrgID, *r.upload, code); err != nil {
			return err
		}
	}
	if _, err := tx.Exec(ctx, "UPDATE project_template_file_attempts SET state=$3,updated_at=clock_timestamp() WHERE org_id=$1 AND id=$2", j.OrgID, r.id, state); err != nil {
		return err
	}
	if _, err := tx.Exec(ctx, "UPDATE project_template_files SET state=$3,error_code=$4,updated_at=clock_timestamp() WHERE org_id=$1 AND id=$2", j.OrgID, r.item.ID, state, code); err != nil {
		return err
	}
	if _, err := initializationEvent(ctx, tx, j.OrgID, r.projectID, "failed", "Processing stopped; explicit human retry required", nil, &j.ID, &code, true); err != nil {
		return err
	}
	return w.audit(ctx, tx, j, r.projectID, "failed", &code)
}
func (w *TemplateFileWorker) Fail(ctx context.Context, j jobqueue.Job, cause error) error {
	in, err := decodeTemplateFileJob(j)
	if err != nil {
		return (jobqueue.Queue{DB: w.Projects.DB}).Fail(ctx, j, "INVALID_JOB_INPUT", true, time.Minute)
	}
	return w.transaction(ctx, j, in, false, func(tx pgx.Tx, r templateAttempt) error {
		if err := w.failAttempt(ctx, tx, j, r, cause); err != nil {
			return err
		}
		return (jobqueue.Queue{}).FailInTx(ctx, tx, j, "TEMPLATE_PROCESSING_STOPPED", true, time.Minute)
	})
}

// Sweep preserves exhausted/expired work as a visible manual-retry obligation.
// It never interrupts a live lease and never erases an older receipt or upload.
func (w *TemplateFileWorker) Sweep(ctx context.Context) error {
	q := jobqueue.Queue{DB: w.Projects.DB}
	if _, err := q.SweepExhausted(ctx, TemplateFileJobKinds, TemplateFileLane); err != nil {
		return err
	}
	rows, err := w.Projects.DB.Query(ctx, `SELECT a.id FROM project_template_file_attempts a JOIN jobs j ON j.id=a.job_id
 WHERE a.state IN('pending','processing') AND (j.state='dead' OR (a.expires_at<=clock_timestamp() AND (j.state<>'running' OR j.lease_until<=clock_timestamp()))) ORDER BY a.created_at,a.id LIMIT 100`)
	if err != nil {
		return err
	}
	ids := []string{}
	for rows.Next() {
		var id string
		if err = rows.Scan(&id); err != nil {
			rows.Close()
			return err
		}
		ids = append(ids, id)
	}
	err = rows.Err()
	rows.Close()
	if err != nil {
		return err
	}
	for _, id := range ids {
		tx, err := w.Projects.DB.Begin(ctx)
		if err != nil {
			return err
		}
		// Org is not supplied by an external caller; obtain it from the exact attempt.
		var org string
		e := tx.QueryRow(ctx, "SELECT org_id FROM project_template_file_attempts WHERE id=$1", id).Scan(&org)
		var r templateAttempt
		if e == nil {
			r, e = templateAttemptRecord(ctx, tx, org, id, false)
		}
		if e == nil {
			var locked string
			e = tx.QueryRow(ctx, "SELECT id FROM organizations WHERE id=$1 FOR SHARE", r.actor.OrgID).Scan(&locked)
		}
		if e == nil {
			_, e = getProject(ctx, tx, r.actor.OrgID, r.projectID, true)
		}
		if e == nil {
			r, e = templateAttemptRecord(ctx, tx, r.actor.OrgID, id, true)
		}
		var jobID string
		var state string
		var expired bool
		if e == nil {
			e = tx.QueryRow(ctx, `SELECT j.id,j.state,(a.expires_at<=clock_timestamp()) FROM project_template_file_attempts a JOIN jobs j ON j.id=a.job_id WHERE a.id=$1
 AND (j.state='dead' OR (a.expires_at<=clock_timestamp() AND (j.state<>'running' OR j.lease_until<=clock_timestamp()))) FOR UPDATE OF j`, id).Scan(&jobID, &state, &expired)
		}
		if e == nil && r.current == r.id && (r.state == "pending" || r.state == "processing") {
			code := "TEMPLATE_ATTEMPTS_EXHAUSTED"
			if expired {
				code = "TEMPLATE_ATTEMPT_EXPIRED"
			}
			j := jobqueue.Job{ID: jobID, OrgID: r.actor.OrgID}
			e = w.failAttempt(ctx, tx, j, r, core.Fail(409, code, "模板处理已停止"))
			if e == nil && state != "dead" {
				_, e = tx.Exec(ctx, "UPDATE jobs SET state='dead',last_error=$2,lease_owner=NULL,lease_until=NULL,updated_at=clock_timestamp() WHERE id=$1", jobID, code)
			}
		}
		if e == nil {
			e = tx.Commit(ctx)
		}
		_ = tx.Rollback(ctx)
		if e != nil && e != pgx.ErrNoRows {
			return e
		}
	}
	return nil
}
