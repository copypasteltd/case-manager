package files

import (
	"context"
	"time"

	"copypaste.hk/platform/internal/authz"
	"copypaste.hk/platform/internal/core"
	"copypaste.hk/platform/internal/identity"
	"copypaste.hk/platform/internal/platform"
	"github.com/jackc/pgx/v5"
)

// ForProjectTemplates composes the EXISTING ordinary upload commands with a
// domain transaction. It is not an HTTP/agent mode and cannot skip scanning,
// hash verification, promotion or ordinary first-version commit checks.
func (s *UploadService) ForProjectTemplates(tx pgx.Tx, attemptID string) *UploadService {
	out := *s
	f := *s.Files
	f.Commands = platform.Commands{DB: f.DB, Tx: tx}
	out.Files = &f
	out.templateAttemptID = attemptID
	return &out
}
func ProjectTemplateTarget(ctx context.Context, db platform.DBTX, a core.Actor, projectID, folderID string, version int64, classification string, write bool) error {
	f, err := authorizeFolder(ctx, db, a, folderID, "folder.read")
	if err != nil {
		return err
	}
	if f.ProjectID == nil || *f.ProjectID != projectID || f.Classification != classification {
		return core.Fail(409, "TEMPLATE_TARGET_CHANGED", "模板文件的固定项目或分类已变化")
	}
	if write {
		if f.Version != version {
			return core.Fail(409, "TEMPLATE_TARGET_CHANGED", "模板文件的固定目录已变化，请先核对原初始化清单")
		}
		if !writable(ctx, db, a.OrgID, f.ProjectID) {
			return core.Fail(409, "PROJECT_READ_ONLY", "项目当前不允许补齐模板文件")
		}
		return authz.Require(ctx, db, a, "file.upload", folderResource(f))
	}
	return nil
}
func ProjectTemplateResultRead(ctx context.Context, db platform.DBTX, a core.Actor, id string) error {
	_, err := authorizeFile(ctx, db, a, id, "file.read")
	return err
}
func templateUploadActor(ctx context.Context, db platform.DBTX, org, id string) (core.Actor, error) {
	a := core.Actor{OrgID: org}
	var state, itemState, current string
	var project, folder, classification string
	var version int64
	var expires time.Time
	err := db.QueryRow(ctx, `SELECT a.actor_id,a.session_id,a.source_channel,a.actor_auth_version,a.org_auth_version,a.state,a.expires_at,
 f.state,f.current_attempt_id,f.project_id,f.folder_id,f.folder_version,f.classification
 FROM project_template_file_attempts a JOIN project_template_files f ON f.org_id=a.org_id AND f.id=a.item_id
 WHERE a.org_id=$1 AND a.id=$2`, org, id).Scan(&a.UserID, &a.SessionID, &a.Channel, &a.AuthVersion, &a.OrgAuthVersion, &state, &expires, &itemState, &current, &project, &folder, &version, &classification)
	if err != nil {
		return a, platform.DatabaseError(err)
	}
	if current != id || (state != "pending" && state != "processing") || state != itemState {
		return a, core.Fail(409, "TEMPLATE_ATTEMPT_SUPERSEDED", "模板文件当前尝试已结束或被明确重试替代")
	}
	if !time.Now().Before(expires) {
		return a, core.Fail(410, "TEMPLATE_ATTEMPT_EXPIRED", "模板文件处理窗口已过期，请本人重新授权重试")
	}
	if err = identity.RequireInteractiveSession(ctx, db, a, false); err != nil {
		return a, err
	}
	var creator string
	if err = db.QueryRow(ctx, "SELECT creator_id FROM projects WHERE org_id=$1 AND id=$2", org, project).Scan(&creator); err != nil {
		return a, err
	}
	if err = authz.Require(ctx, db, a, "project.update", authz.Resource{Type: "project", ID: project, ProjectID: &project, OwnerID: &creator, Classification: classification}); err != nil {
		return a, err
	}
	return a, ProjectTemplateTarget(ctx, db, a, project, folder, version, classification, true)
}
func (s *UploadService) projectTemplateUploadAccess(ctx context.Context, db platform.DBTX, a core.Actor, u Upload) error {
	var attempt string
	err := db.QueryRow(ctx, "SELECT id FROM project_template_file_attempts WHERE org_id=$1 AND upload_id=$2", a.OrgID, u.ID).Scan(&attempt)
	if err == pgx.ErrNoRows {
		if s.templateAttemptID != "" {
			return core.Missing()
		}
		return nil
	}
	if err != nil {
		return err
	}
	if s.templateAttemptID != attempt {
		return core.Missing()
	}
	fixed, err := templateUploadActor(ctx, db, a.OrgID, attempt)
	if err != nil {
		return err
	}
	if fixed.UserID != a.UserID || fixed.SessionID != a.SessionID || fixed.Channel != a.Channel || fixed.AuthVersion != a.AuthVersion || fixed.OrgAuthVersion != a.OrgAuthVersion {
		return core.Fail(412, "AUTHORIZATION_CHANGED", "模板文件仅使用本次固定原始登录授权")
	}
	return nil
}

// Every normal storage checkpoint also checks the original template authority;
// changing the owner/channel to a fresh account or session never renews it.
func projectTemplateWorkerAllowed(ctx context.Context, db platform.DBTX, u Upload) error {
	var attempt, org string
	err := db.QueryRow(ctx, "SELECT id,org_id FROM project_template_file_attempts WHERE upload_id=$1", u.ID).Scan(&attempt, &org)
	if err == pgx.ErrNoRows {
		return nil
	}
	if err != nil {
		return err
	}
	_, err = templateUploadActor(ctx, db, org, attempt)
	return err
}
func (s *UploadService) projectTemplateCreateAccess(ctx context.Context, tx pgx.Tx, a core.Actor, in UploadCreate) error {
	if s.templateAttemptID == "" {
		return nil
	}
	fixed, err := templateUploadActor(ctx, tx, a.OrgID, s.templateAttemptID)
	if err != nil {
		return err
	}
	if fixed.UserID != a.UserID || fixed.SessionID != a.SessionID || fixed.Channel != a.Channel || fixed.AuthVersion != a.AuthVersion || fixed.OrgAuthVersion != a.OrgAuthVersion {
		return core.Forbidden()
	}
	var same bool
	err = tx.QueryRow(ctx, `SELECT a.upload_id IS NULL AND f.folder_id=$3 AND f.name=$4 AND f.media_type=$5 AND f.size_bytes::text=$6
 AND 'source-sha256-v2:'||f.sha256=$7 FROM project_template_file_attempts a JOIN project_template_files f ON f.org_id=a.org_id AND f.id=a.item_id WHERE a.org_id=$1 AND a.id=$2`, a.OrgID, s.templateAttemptID, in.FolderID, in.Name, in.MediaType, in.SizeBytes, in.SourceFingerprint).Scan(&same)
	if err != nil {
		return err
	}
	if !same || in.FileID != nil || in.BaseVersionID != nil {
		return core.Fail(409, "TEMPLATE_SOURCE_CHANGED", "模板文件输入与固定清单不一致")
	}
	return nil
}
