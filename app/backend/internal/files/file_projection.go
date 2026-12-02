package files

import (
	"context"

	"copypaste.hk/platform/internal/core"
	"copypaste.hk/platform/internal/platform"
)

// Only the already sliced page is projected. All authorization arguments come
// from this statement's current file/folder rows and the current request actor.
// CASE preserves presentFile's authorization short circuits. Unlike its
// writable/authz bool checks, any database failure here fails the whole page.
const filePageProjectionSQL = `
WITH current_page AS MATERIALIZED (
    SELECT wanted.ordinal, ` + fileColumns + `,
        CASE WHEN d.project_id IS NULL THEN true
            ELSE p.id IS NOT NULL AND p.state NOT IN ('closing','archived','cancelled') END AS can_write,
        f.legal_hold OR EXISTS(SELECT 1 FROM retention_holds h WHERE h.org_id=f.org_id AND h.file_id=f.id
            AND (h.valid_until IS NULL OR h.valid_until>now())
            AND NOT EXISTS(SELECT 1 FROM retention_hold_releases r WHERE r.org_id=h.org_id AND r.hold_id=h.id)) AS held
    FROM unnest($1::uuid[]) WITH ORDINALITY AS wanted(id,ordinal)
    JOIN files f ON f.org_id=$2::uuid AND f.id=wanted.id
    JOIN folders d ON d.org_id=f.org_id AND d.id=f.folder_id
    LEFT JOIN projects p ON p.org_id=d.org_id AND p.id=d.project_id
), projected AS MATERIALIZED (
    SELECT c.*,
        CASE WHEN c.can_write AND c.state='active'
            THEN can_access($2::uuid,$3::uuid,'file.update','file',c.id,c.project_id,c.creator_id,c.classification,$4::text,$5::boolean) ELSE false END AS can_update,
        CASE WHEN c.can_write AND c.state='active'
            THEN can_access($2::uuid,$3::uuid,'file.move','file',c.id,c.project_id,c.creator_id,c.classification,$4::text,$5::boolean) ELSE false END AS can_move,
        CASE WHEN c.can_write AND c.state='active' AND NOT c.held
            THEN can_access($2::uuid,$3::uuid,'file.trash','file',c.id,c.project_id,c.creator_id,c.classification,$4::text,$5::boolean) ELSE false END AS can_trash,
        CASE WHEN c.can_write AND c.state='trashed'
            THEN can_access($2::uuid,$3::uuid,'file.restore','file',c.id,c.project_id,c.creator_id,c.classification,$4::text,$5::boolean) ELSE false END AS can_restore,
        can_access($2::uuid,$3::uuid,'file.restore','file',c.id,c.project_id,c.creator_id,c.classification,$4::text,$5::boolean) AS history_restore_allowed
    FROM current_page c
), capabilities AS MATERIALIZED (
    SELECT p.*, CASE WHEN p.history_restore_allowed
        THEN can_access($2::uuid,$3::uuid,'file.read','file',p.id,p.project_id,p.creator_id,p.classification,$4::text,$5::boolean) ELSE false END AS can_view_history_restores
    FROM projected p
)
SELECT ordinal,id,version,created_at,updated_at,project_id,folder_id,creator_id,name,classification,current_version_id,state,legal_hold,
    can_update,can_move,can_trash,can_restore,
    can_write AND state='active' AND current_version_id IS NOT NULL AND can_view_history_restores AS can_restore_history,
    can_view_history_restores
FROM capabilities ORDER BY ordinal`

func projectFilePage(ctx context.Context, db platform.DBTX, a core.Actor, page []File) ([]File, error) {
	if len(page) == 0 {
		return page, nil
	}
	if len(page) > 100 {
		return nil, core.Fail(500, "FILE_PROJECTION_INCOMPLETE", "文件页能力投影不完整")
	}
	ids := make([]string, len(page))
	seen := make(map[string]bool, len(page))
	for i, f := range page {
		if !core.ValidID(f.ID) || seen[f.ID] {
			return nil, core.Fail(500, "FILE_PROJECTION_INCOMPLETE", "文件页能力投影不完整")
		}
		ids[i], seen[f.ID] = f.ID, true
	}
	rows, err := db.Query(ctx, filePageProjectionSQL, ids, a.OrgID, a.UserID, a.Channel, a.RunID != "")
	if err != nil {
		return nil, platform.DatabaseError(err)
	}
	defer rows.Close()
	projected := make([]File, len(page))
	seen = make(map[string]bool, len(page))
	n := 0
	for rows.Next() {
		var ordinal int64
		var f File
		err = rows.Scan(&ordinal, &f.ID, &f.Version, &f.CreatedAt, &f.UpdatedAt, &f.ProjectID, &f.FolderID, &f.CreatorID,
			&f.Name, &f.Classification, &f.CurrentVersionID, &f.State, &f.LegalHold,
			&f.CanUpdate, &f.CanMove, &f.CanTrash, &f.CanRestore, &f.CanRestoreHistory, &f.CanViewHistoryRestores)
		if err != nil {
			return nil, platform.DatabaseError(err)
		}
		if n >= len(page) || ordinal != int64(n+1) || seen[f.ID] || f.ID != page[n].ID {
			return nil, core.Fail(500, "FILE_PROJECTION_INCOMPLETE", "文件页能力投影不完整")
		}
		if !sameFilePageBasis(page[n], f) {
			return nil, core.Fail(409, "FILE_PAGE_CHANGED", "文件页已变化，请重新查询")
		}
		// Keep the original page metadata/order, publishing caps only after every
		// row, ordinal and statement result has been validated successfully.
		projected[n] = page[n]
		projected[n].CanUpdate, projected[n].CanMove = f.CanUpdate, f.CanMove
		projected[n].CanTrash, projected[n].CanRestore = f.CanTrash, f.CanRestore
		projected[n].CanRestoreHistory, projected[n].CanViewHistoryRestores = f.CanRestoreHistory, f.CanViewHistoryRestores
		seen[f.ID] = true
		n++
	}
	if err = rows.Err(); err != nil {
		return nil, platform.DatabaseError(err)
	}
	if n != len(page) {
		return nil, core.Fail(500, "FILE_PROJECTION_INCOMPLETE", "文件页能力投影不完整")
	}
	return projected, nil
}

func sameFilePageBasis(a, b File) bool {
	return a.ID == b.ID && a.Version == b.Version && a.CreatedAt.Equal(b.CreatedAt) && a.UpdatedAt.Equal(b.UpdatedAt) &&
		sameID(a.ProjectID, b.ProjectID) && a.FolderID == b.FolderID && sameID(a.CreatorID, b.CreatorID) && a.Name == b.Name &&
		a.Classification == b.Classification && sameID(a.CurrentVersionID, b.CurrentVersionID) && a.State == b.State && a.LegalHold == b.LegalHold
}
