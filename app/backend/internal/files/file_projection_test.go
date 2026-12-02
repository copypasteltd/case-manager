package files

import (
	"context"
	"errors"
	"reflect"
	"testing"
	"time"

	"copypaste.hk/platform/internal/core"
	"copypaste.hk/platform/internal/platform"
	"github.com/jackc/pgx/v5"
)

// These doubles exercise the DBTX/Rows contract without a database or new dependency.
type fileProjection176DB struct {
	platform.DBTX
	rows     *fileProjection176Rows
	queryErr error
	calls    int
	ctx      context.Context
	query    string
	args     []any
}

func (d *fileProjection176DB) Query(ctx context.Context, query string, args ...any) (pgx.Rows, error) {
	d.calls++
	d.ctx, d.query, d.args = ctx, query, args
	if d.queryErr != nil {
		return nil, d.queryErr
	}
	return d.rows, nil
}

type fileProjection176Rows struct {
	pgx.Rows
	values  [][]any
	next    int
	scanAt  int
	scanErr error
	rowsErr error
	closed  bool
}

func (r *fileProjection176Rows) Close()     { r.closed = true }
func (r *fileProjection176Rows) Err() error { return r.rowsErr }
func (r *fileProjection176Rows) Next() bool {
	if r.next >= len(r.values) {
		return false
	}
	r.next++
	return true
}
func (r *fileProjection176Rows) Scan(dest ...any) error {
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

func fileProjection176File() File {
	owner, project, head := core.NewID(), core.NewID(), core.NewID()
	now := time.Date(2025, 1, 1, 0, 0, 0, 0, time.UTC)
	return File{ID: core.NewID(), Version: 7, CreatedAt: now, UpdatedAt: now, ProjectID: &project,
		FolderID: core.NewID(), CreatorID: &owner, Name: "synthetic", Classification: "project_restricted",
		CurrentVersionID: &head, State: "active"}
}
func fileProjection176Values(ordinal int64, f File) []any {
	return []any{ordinal, f.ID, f.Version, f.CreatedAt, f.UpdatedAt, f.ProjectID, f.FolderID, f.CreatorID,
		f.Name, f.Classification, f.CurrentVersionID, f.State, f.LegalHold,
		f.CanUpdate, f.CanMove, f.CanTrash, f.CanRestore, f.CanRestoreHistory, f.CanViewHistoryRestores}
}

func TestFileProjection176BoundsAndEmpty(t *testing.T) {
	for _, empty := range [][]File{nil, {}} {
		db := &fileProjection176DB{}
		got, err := projectFilePage(context.Background(), db, core.Actor{}, empty)
		if err != nil || !reflect.DeepEqual(got, empty) || db.calls != 0 {
			t.Fatal("empty projection queried or changed page")
		}
	}
	valid := fileProjection176File()
	for name, page := range map[string][]File{
		"too_many": make([]File, 101), "duplicate_input": {valid, valid}, "invalid_id": {{ID: "invalid"}},
	} {
		t.Run(name, func(t *testing.T) {
			db := &fileProjection176DB{}
			got, err := projectFilePage(context.Background(), db, core.Actor{}, page)
			if err == nil || got != nil || db.calls != 0 {
				t.Fatal("invalid projection input was not rejected before SQL")
			}
		})
	}
}

func TestFileProjection176MaxPageActorOrderAndAtomicCopy(t *testing.T) {
	for _, run := range []string{"", core.NewID()} {
		page, want := make([]File, 100), make([]File, 100)
		rows := &fileProjection176Rows{}
		ids := make([]string, 100)
		for i := range page {
			page[i] = fileProjection176File()
			if i%2 == 0 {
				page[i].ProjectID, page[i].CurrentVersionID = nil, nil
			}
			page[i].LegalHold = i%3 == 0
			want[i] = page[i]
			want[i].CanUpdate, want[i].CanMove, want[i].CanTrash = i%2 == 0, i%3 == 0, i%5 == 0
			want[i].CanRestore, want[i].CanRestoreHistory, want[i].CanViewHistoryRestores = i%7 == 0, i%11 == 0, i%13 == 0
			rows.values = append(rows.values, fileProjection176Values(int64(i+1), want[i]))
			ids[i] = page[i].ID
		}
		original := append([]File(nil), page...)
		db := &fileProjection176DB{rows: rows}
		a := core.Actor{OrgID: core.NewID(), UserID: core.NewID(), Channel: "android", RunID: run}
		ctx, cancel := context.WithCancel(context.Background())
		got, err := projectFilePage(ctx, db, a, page)
		cancel()
		if err != nil || !reflect.DeepEqual(got, want) || !reflect.DeepEqual(page, original) || db.calls != 1 || !rows.closed {
			t.Fatal("max page order/capability mapping/atomic copy failed")
		}
		if db.ctx != ctx || db.query != filePageProjectionSQL || !reflect.DeepEqual(db.args, []any{ids, a.OrgID, a.UserID, a.Channel, run != ""}) {
			t.Fatal("projection did not use exact current page and current actor on the same DBTX/context")
		}
		got[0].CanMove = !got[0].CanMove
		if !reflect.DeepEqual(page, original) {
			t.Fatal("published capabilities alias original page")
		}
	}
}

func TestFileProjection176RejectsIncompleteResults(t *testing.T) {
	one, two := fileProjection176File(), fileProjection176File()
	one.CanUpdate, two.CanMove = true, true
	boom := errors.New("synthetic projection failure")
	cases := []struct {
		name                       string
		values                     [][]any
		queryErr, scanErr, rowsErr error
		scanAt                     int
	}{
		{name: "sql_error", queryErr: boom},
		{name: "scan_after_row", values: [][]any{fileProjection176Values(1, one), fileProjection176Values(2, two)}, scanErr: boom, scanAt: 2},
		{name: "rows_error_without_row", rowsErr: boom},
		{name: "error_after_row", values: [][]any{fileProjection176Values(1, one)}, rowsErr: boom},
		{name: "error_after_all_rows", values: [][]any{fileProjection176Values(1, one), fileProjection176Values(2, two)}, rowsErr: boom},
		{name: "missing_all"},
		{name: "missing", values: [][]any{fileProjection176Values(1, one)}},
		{name: "extra", values: [][]any{fileProjection176Values(1, one), fileProjection176Values(2, two), fileProjection176Values(3, fileProjection176File())}},
		{name: "duplicate", values: [][]any{fileProjection176Values(1, one), fileProjection176Values(2, one)}},
		{name: "extra_id", values: [][]any{fileProjection176Values(1, one), fileProjection176Values(2, fileProjection176File())}},
		{name: "out_of_order", values: [][]any{fileProjection176Values(2, two), fileProjection176Values(1, one)}},
		{name: "zero_ordinal", values: [][]any{fileProjection176Values(0, one)}},
		{name: "negative_ordinal", values: [][]any{fileProjection176Values(-1, one)}},
		{name: "high_ordinal", values: [][]any{fileProjection176Values(101, one)}},
		{name: "duplicate_ordinal", values: [][]any{fileProjection176Values(1, one), fileProjection176Values(1, two)}},
	}
	for _, tc := range cases {
		t.Run(tc.name, func(t *testing.T) {
			page := []File{one, two}
			original := append([]File(nil), page...)
			rows := &fileProjection176Rows{values: tc.values, scanErr: tc.scanErr, scanAt: tc.scanAt, rowsErr: tc.rowsErr}
			db := &fileProjection176DB{rows: rows, queryErr: tc.queryErr}
			got, err := projectFilePage(context.Background(), db, core.Actor{}, page)
			if err == nil || got != nil || !reflect.DeepEqual(page, original) || db.calls != 1 || (tc.queryErr == nil && !rows.closed) {
				t.Fatal("projection failure returned/modified a partial page or leaked rows")
			}
			if tc.queryErr != nil || tc.scanErr != nil || tc.rowsErr != nil {
				if !errors.Is(err, boom) {
					t.Fatal("database failure was replaced with default allow/false")
				}
			}
		})
	}
}

func TestFileProjection176RejectsChangedBasis(t *testing.T) {
	for name, change := range map[string]func(*File){
		"version": func(f *File) { f.Version++ }, "created": func(f *File) { f.CreatedAt = f.CreatedAt.Add(time.Second) },
		"updated": func(f *File) { f.UpdatedAt = f.UpdatedAt.Add(time.Second) }, "project": func(f *File) { id := core.NewID(); f.ProjectID = &id },
		"project_nil": func(f *File) { f.ProjectID = nil }, "folder": func(f *File) { f.FolderID = core.NewID() },
		"owner": func(f *File) { id := core.NewID(); f.CreatorID = &id }, "owner_nil": func(f *File) { f.CreatorID = nil },
		"name": func(f *File) { f.Name += " changed" }, "classification": func(f *File) { f.Classification = "internal" },
		"head": func(f *File) { id := core.NewID(); f.CurrentVersionID = &id }, "head_nil": func(f *File) { f.CurrentVersionID = nil },
		"state": func(f *File) { f.State = "trashed" }, "legal_hold": func(f *File) { f.LegalHold = !f.LegalHold },
	} {
		t.Run(name, func(t *testing.T) {
			first, original := fileProjection176File(), fileProjection176File()
			changed := original
			change(&changed)
			changed.CanUpdate, changed.CanMove, changed.CanTrash, changed.CanRestore, changed.CanRestoreHistory, changed.CanViewHistoryRestores = true, true, true, true, true, true
			page := []File{first, original}
			rows := &fileProjection176Rows{values: [][]any{fileProjection176Values(1, first), fileProjection176Values(2, changed)}}
			got, err := projectFilePage(context.Background(), &fileProjection176DB{rows: rows}, core.Actor{}, page)
			if err == nil || core.PublicError(err).Code != "FILE_PAGE_CHANGED" || got != nil || !reflect.DeepEqual(page, []File{first, original}) || !rows.closed {
				t.Fatal("new authorization was mixed with an old metadata row")
			}
		})
	}
}
