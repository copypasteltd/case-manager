package finance

import (
	"context"
	"encoding/json"
	"strings"

	"copypaste.hk/platform/internal/core"
	"copypaste.hk/platform/internal/platform"
)

// Project only the already authorized, sliced IDs in the caller's transaction.
// No source/authority query belongs here; expiry still uses the DB clock per row.
const reportExportPageProjectionSQL = `SELECT wanted.ordinal,e.id,e.job_id,e.filters,CASE WHEN e.expires_at<=clock_timestamp() THEN 'expired' ELSE j.state END,j.attempt,j.last_error,e.created_at,e.expires_at,
        (s.payload->'report'->'summary'->>'as_of')::timestamptz,s.row_count,s.csv_bytes,s.csv_sha256
        FROM unnest($1::uuid[]) WITH ORDINALITY AS wanted(id,ordinal)
        JOIN finance_report_exports e ON e.id=wanted.id
        JOIN jobs j ON j.org_id=e.org_id AND j.id=e.job_id LEFT JOIN finance_report_snapshots s ON s.org_id=e.org_id AND s.export_id=e.id
        WHERE e.org_id=$2 AND e.requester_id=$3 ORDER BY wanted.ordinal`

func projectReportExportPage(ctx context.Context, db platform.DBTX, a core.Actor, ids []string) ([]ReportExport, error) {
	if len(ids) == 0 {
		return []ReportExport{}, nil
	}
	incomplete := core.Fail(500, "EXPORT_PROJECTION_INCOMPLETE", "导出页元数据投影不完整")
	if len(ids) > 100 {
		return nil, incomplete
	}
	seen := make(map[string]bool, len(ids))
	for _, id := range ids {
		key := strings.ToLower(id)
		if !core.ValidID(id) || seen[key] {
			return nil, incomplete
		}
		seen[key] = true
	}
	rows, err := db.Query(ctx, reportExportPageProjectionSQL, ids, a.OrgID, a.UserID)
	if err != nil {
		return nil, platform.DatabaseError(err)
	}
	defer rows.Close()
	projected := make([]ReportExport, 0, len(ids))
	for rows.Next() {
		var ordinal int64
		var item ReportExport
		var filters []byte
		err = rows.Scan(&ordinal, &item.ID, &item.JobID, &filters, &item.State, &item.Attempt, &item.ErrorCode,
			&item.CreatedAt, &item.ExpiresAt, &item.AsOf, &item.RowCount, &item.CSVBytes, &item.CSVSHA256)
		if err != nil {
			return nil, platform.DatabaseError(err)
		}
		n := len(projected)
		// Unique input IDs plus exact sequential ID/ordinal equality prove coverage.
		if n >= len(ids) || ordinal != int64(n+1) || item.ID != ids[n] {
			return nil, incomplete
		}
		if err = json.Unmarshal(filters, &item.Filters); err != nil {
			return nil, incomplete
		}
		if item.State == "expired" {
			item.AsOf, item.RowCount, item.CSVBytes, item.CSVSHA256 = nil, nil, nil, nil
		}
		item.CanCancel = item.State == "queued" || item.State == "running" || item.State == "retry_wait"
		item.CanDownload = item.State == "succeeded" && item.CSVSHA256 != nil
		projected = append(projected, item)
	}
	if err = rows.Err(); err != nil {
		return nil, platform.DatabaseError(err)
	}
	if len(projected) != len(ids) {
		return nil, incomplete
	}
	return projected, nil
}
