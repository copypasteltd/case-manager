package finance

import (
	"context"
	"encoding/json"
	"errors"
	"fmt"
	"reflect"
	"strings"
	"testing"
	"time"

	"copypaste.hk/platform/internal/core"
	"copypaste.hk/platform/internal/platform"
	"github.com/jackc/pgx/v5"
	"github.com/jackc/pgx/v5/pgconn"
)

// Only Query and Rows operations used by the helper are implemented; other I/O panics.
type reportProjection180DB struct {
	platform.DBTX
	rows     *reportProjection180Rows
	queryErr error
	calls    int
	ctx      context.Context
	sql      string
	args     []any
}

func (d *reportProjection180DB) Query(ctx context.Context, sql string, args ...any) (pgx.Rows, error) {
	d.calls++
	d.ctx, d.sql, d.args = ctx, sql, args
	return d.rows, d.queryErr
}

type reportProjection180Rows struct {
	pgx.Rows
	values           [][]any
	next, scanAt     int
	scanErr, rowsErr error
	closed           bool
}

func (r *reportProjection180Rows) Close()     { r.closed = true }
func (r *reportProjection180Rows) Err() error { return r.rowsErr }
func (r *reportProjection180Rows) Next() bool {
	if r.next >= len(r.values) {
		return false
	}
	r.next++
	return true
}
func (r *reportProjection180Rows) Scan(dest ...any) error {
	if r.scanErr != nil && r.next == r.scanAt {
		return r.scanErr
	}
	values := r.values[r.next-1]
	if len(values) != len(dest) {
		return errors.New("projection double scan width")
	}
	for i := range dest {
		reflect.ValueOf(dest[i]).Elem().Set(reflect.ValueOf(values[i]))
	}
	return nil
}
func reportProjection180Item(i, mask int, state string) ReportExport {
	at := time.Date(2026, 1, 2, 3, 4, i, 0, time.UTC)
	count, size, sha, code := i, int64(i*19), fmt.Sprintf("%064x", i), "SYNTHETIC_ERROR"
	item := ReportExport{ID: fmt.Sprintf("aaaaaaaa-0000-4000-8000-%012x", i), JobID: fmt.Sprintf("bbbbbbbb-0000-4000-8000-%012x", i),
		State: state, Attempt: i, CreatedAt: at, ExpiresAt: at.Add(time.Hour)}
	if err := json.Unmarshal([]byte(`{"kind":"cash","project_id":"cccccccc-0000-4000-8000-000000000001","unknown":"ignored"}`), &item.Filters); err != nil {
		panic(err)
	}
	if mask&1 != 0 {
		item.ErrorCode = &code
	}
	if mask&2 != 0 {
		item.AsOf = &at
	}
	if mask&4 != 0 {
		item.RowCount = &count
	}
	if mask&8 != 0 {
		item.CSVBytes = &size
	}
	if mask&16 != 0 {
		item.CSVSHA256 = &sha
	}
	return item
}
func reportProjection180Values(ordinal int64, item ReportExport) []any {
	filters, err := json.Marshal(item.Filters)
	if err != nil {
		panic(err)
	}
	return []any{ordinal, item.ID, item.JobID, filters, item.State, item.Attempt, item.ErrorCode,
		item.CreatedAt, item.ExpiresAt, item.AsOf, item.RowCount, item.CSVBytes, item.CSVSHA256}
}
func reportProjection180Oracle(item ReportExport) ReportExport {
	if item.State == "expired" {
		item.AsOf, item.RowCount, item.CSVBytes, item.CSVSHA256 = nil, nil, nil, nil
	}
	item.CanCancel = map[string]bool{"queued": true, "running": true, "retry_wait": true}[item.State]
	item.CanDownload = map[string]bool{"succeeded": true}[item.State] && item.CSVSHA256 != nil
	return item
}
func TestReportExportProjectionBounds(t *testing.T) {
	for _, ids := range [][]string{nil, {}} {
		db := &reportProjection180DB{}
		got, err := projectReportExportPage(context.Background(), db, core.Actor{}, ids)
		if err != nil || got == nil || len(got) != 0 || db.calls != 0 {
			t.Fatal("empty must return nonnil empty without SQL")
		}
	}
	id := reportProjection180Item(1, 0, "queued").ID
	for name, ids := range map[string][]string{"over100": make([]string, 101), "duplicate": {id, id},
		"case_duplicate": {id, strings.ToUpper(id)}, "invalid": {"not-a-uuid"}, "empty_id": {""}, "invalid_after_valid": {id, "bad"}} {
		t.Run(name, func(t *testing.T) {
			db := &reportProjection180DB{}
			got, err := projectReportExportPage(context.Background(), db, core.Actor{}, ids)
			if got != nil || db.calls != 0 || err == nil || core.PublicError(err).Code != "EXPORT_PROJECTION_INCOMPLETE" {
				t.Fatal("invalid inventory must fail before SQL")
			}
		})
	}
}
func TestReportExportProjectionMetadata(t *testing.T) {
	for _, raw := range []string{`{}`, `null`, `{"kind":"cash","project_id":"cccccccc-0000-4000-8000-000000000001","unknown":"ignored"}`} {
		item := reportProjection180Item(0, 31, "succeeded")
		emptySHA := ""
		item.CSVSHA256, item.Filters = &emptySHA, ReportQuery{}
		if err := json.Unmarshal([]byte(raw), &item.Filters); err != nil {
			t.Fatal(err)
		}
		values := reportProjection180Values(1, item)
		values[3] = []byte(raw)
		rows := &reportProjection180Rows{values: [][]any{values}}
		db := &reportProjection180DB{rows: rows}
		got, err := projectReportExportPage(context.Background(), db, core.Actor{}, []string{item.ID})
		if err != nil || !reflect.DeepEqual(got, []ReportExport{reportProjection180Oracle(item)}) || db.calls != 1 || !rows.closed {
			t.Fatal("original JSON semantics, zero counts and present empty SHA differ")
		}
	}
	for _, state := range []string{"queued", "running", "retry_wait", "succeeded", "dead", "cancelled", "expired", "unknown"} {
		for mask := 0; mask < 32; mask++ {
			t.Run(fmt.Sprintf("%s/nullable_%02d", state, mask), func(t *testing.T) {
				item := reportProjection180Item(1, mask, state)
				rows := &reportProjection180Rows{values: [][]any{reportProjection180Values(1, item)}}
				db := &reportProjection180DB{rows: rows}
				got, err := projectReportExportPage(context.Background(), db, core.Actor{}, []string{item.ID})
				if err != nil || !reflect.DeepEqual(got, []ReportExport{reportProjection180Oracle(item)}) || db.calls != 1 || !rows.closed {
					t.Fatal("all 14 metadata fields/caps/expired clearing differ")
				}
			})
		}
	}
}
func TestReportExportProjectionEveryPageOracle(t *testing.T) {
	const wantSQL = `SELECT wanted.ordinal,e.id,e.job_id,e.filters,CASE WHEN e.expires_at<=clock_timestamp() THEN 'expired' ELSE j.state END,j.attempt,j.last_error,e.created_at,e.expires_at,
        (s.payload->'report'->'summary'->>'as_of')::timestamptz,s.row_count,s.csv_bytes,s.csv_sha256
        FROM unnest($1::uuid[]) WITH ORDINALITY AS wanted(id,ordinal)
        JOIN finance_report_exports e ON e.id=wanted.id
        JOIN jobs j ON j.org_id=e.org_id AND j.id=e.job_id LEFT JOIN finance_report_snapshots s ON s.org_id=e.org_id AND s.export_id=e.id
        WHERE e.org_id=$2 AND e.requester_id=$3 ORDER BY wanted.ordinal`
	ctx, cancel := context.WithCancel(context.Background())
	defer cancel()
	a := core.Actor{OrgID: "dddddddd-0000-4000-8000-000000000001", UserID: "eeeeeeee-0000-4000-8000-000000000001", Channel: "android"}
	for n := 1; n <= 100; n++ {
		t.Run(fmt.Sprintf("N%03d", n), func(t *testing.T) {
			for variant := 0; variant < 3; variant++ {
				ids, want := make([]string, n), make([]ReportExport, n)
				rows := &reportProjection180Rows{}
				for i := range ids {
					slot := i
					if variant == 1 {
						slot = n - 1 - i
					}
					if variant == 2 {
						slot = (i + 1) % n
					}
					state := []string{"queued", "running", "retry_wait", "succeeded", "dead", "cancelled", "expired", "unknown"}[(slot+3*variant)%8]
					item := reportProjection180Item(slot+1, (slot+17*variant)%32, state)
					ids[i], want[i] = item.ID, reportProjection180Oracle(item)
					rows.values = append(rows.values, reportProjection180Values(int64(i+1), item))
				}
				original := append([]string(nil), ids...)
				db := &reportProjection180DB{rows: rows}
				got, err := projectReportExportPage(ctx, db, a, ids)
				if err != nil || !reflect.DeepEqual(got, want) || !reflect.DeepEqual(ids, original) || db.calls != 1 || !rows.closed {
					t.Fatal("deterministic reorder/metadata mutation oracle failed")
				}
				if db.ctx != ctx || strings.Join(strings.Fields(db.sql), " ") != strings.Join(strings.Fields(wantSQL), " ") || !reflect.DeepEqual(db.args, []any{original, a.OrgID, a.UserID}) {
					t.Fatal("exact parameterized metadata-only SQL, actor, IDs or context differ")
				}
			}
		})
	}
}
func TestReportExportProjectionFailuresAreAtomic(t *testing.T) {
	one, two := reportProjection180Item(1, 31, "succeeded"), reportProjection180Item(2, 31, "running")
	v := func(ordinal int64, item ReportExport) []any { return reportProjection180Values(ordinal, item) }
	badJSON, badShape := v(2, two), v(2, two)
	badJSON[3], badShape[3] = []byte("{private-payload"), []byte("[]")
	boom := errors.New("private SQL/payload must not become a public error")
	cases := []struct {
		name                       string
		values                     [][]any
		queryErr, scanErr, rowsErr error
		scanAt                     int
	}{
		{name: "query", queryErr: boom}, {name: "mapped_db", queryErr: &pgconn.PgError{Code: "40001", Message: "private SQL"}},
		{name: "scan_after_row", values: [][]any{v(1, one), v(2, two)}, scanErr: boom, scanAt: 2},
		{name: "rows_error_empty", rowsErr: boom}, {name: "rows_error_partial", values: [][]any{v(1, one)}, rowsErr: boom},
		{name: "rows_error_full", values: [][]any{v(1, one), v(2, two)}, rowsErr: boom},
		{name: "json_after_row", values: [][]any{v(1, one), badJSON}}, {name: "json_shape", values: [][]any{v(1, one), badShape}},
		{name: "missing_all"}, {name: "missing", values: [][]any{v(1, one)}},
		{name: "extra", values: [][]any{v(1, one), v(2, two), v(3, one)}},
		{name: "duplicate_id", values: [][]any{v(1, one), v(2, one)}},
		{name: "extra_id", values: [][]any{v(1, one), v(2, reportProjection180Item(3, 31, "succeeded"))}},
		{name: "row_order", values: [][]any{v(2, two), v(1, one)}}, {name: "id_order", values: [][]any{v(1, two), v(2, one)}},
		{name: "zero_ordinal", values: [][]any{v(0, one)}}, {name: "negative_ordinal", values: [][]any{v(-1, one)}},
		{name: "high_ordinal", values: [][]any{v(101, one)}}, {name: "duplicate_ordinal", values: [][]any{v(1, one), v(1, two)}},
	}
	for _, tc := range cases {
		t.Run(tc.name, func(t *testing.T) {
			rows := &reportProjection180Rows{values: tc.values, scanErr: tc.scanErr, scanAt: tc.scanAt, rowsErr: tc.rowsErr}
			db := &reportProjection180DB{rows: rows, queryErr: tc.queryErr}
			got, err := projectReportExportPage(context.Background(), db, core.Actor{}, []string{one.ID, two.ID})
			if got != nil || err == nil || db.calls != 1 || (tc.queryErr == nil && !rows.closed) {
				t.Fatal("failure published a partial inventory or leaked rows")
			}
			code := "EXPORT_PROJECTION_INCOMPLETE"
			if tc.name == "mapped_db" {
				code = "CONCURRENT_MODIFICATION"
			} else if tc.queryErr != nil || tc.scanErr != nil || tc.rowsErr != nil {
				code = "INTERNAL_ERROR"
				if !errors.Is(err, boom) {
					t.Fatal("database error did not follow platform.DatabaseError contract")
				}
			}
			if core.PublicError(err).Code != code || strings.Contains(core.PublicError(err).Message, "private") {
				t.Fatal("incorrect or unsafe public error")
			}
		})
	}
}
