package httpapi

import (
	"context"
	"encoding/json"
	"reflect"
	"sort"
	"strconv"
	"strings"
	"testing"
	"time"

	"copypaste.hk/platform/internal/core"
	storage "copypaste.hk/platform/internal/files"
	"copypaste.hk/platform/internal/platform"
)

type fileProjection176Measurement struct {
	Kind              string `json:"kind"`
	Scenario          string `json:"scenario"`
	ScopeClass        string `json:"scope_class"`
	State             string `json:"state"`
	PageSize          int    `json:"page_size"`
	Page              string `json:"page"`
	Repeat            int    `json:"repeat"`
	WallNS            int64  `json:"wall_ns"`
	SQLClientObserved uint64 `json:"sql_client_observed"`
	Rows              int    `json:"rows"`
	OracleEqual       bool   `json:"oracle_equal"`
	HasNext           bool   `json:"has_next"`
}

type fileProjection176Seed struct {
	ID             string    `json:"id"`
	FolderID       string    `json:"folder_id"`
	Name           string    `json:"name"`
	Classification string    `json:"classification"`
	State          string    `json:"state"`
	Head           *string   `json:"head"`
	Hold           string    `json:"hold"`
	UpdatedAt      time.Time `json:"updated_at"`
	ProjectID      *string   `json:"-"`
	Writable       bool      `json:"-"`
}

func fileProjection176Capabilities(f storage.File) [6]bool {
	return [6]bool{f.CanUpdate, f.CanMove, f.CanTrash, f.CanRestore, f.CanRestoreHistory, f.CanViewHistoryRestores}
}

// Measures only the optimized Files call, not fixture setup, authentication,
// JSON logging or the unchanged detail-service oracle. Metadata is synthetic;
// no upload, object provider, cross-request authorization cache or p95 claim.
func TestOptimization176FileProjection(t *testing.T) {
	t.Setenv("CP_OBSERVABILITY_ENABLED", "true")
	t.Setenv("CP_OBSERVABILITY_SAMPLE_EVERY", "1")
	f := setup(t) // Existing native CP_ENV=test / explicit isolated-loopback gate.
	ctx := context.Background()
	check := func(ok bool) {
		t.Helper()
		if !ok {
			t.Fatal("measurement176 file baseline invariant failed")
		}
	}
	exec := func(sql string, args ...any) {
		t.Helper()
		_, err := f.owner.Exec(ctx, sql, args...)
		check(err == nil) // Never emit DB errors, SQL, parameters or identities.
	}
	authenticate := func(token string) core.Actor {
		t.Helper()
		a, err := f.api.Identity.Authenticate(ctx, token)
		check(err == nil)
		return a
	}
	observation := platform.ReadDatabaseObservation(f.api.DB)
	check(observation.Enabled && observation.SampleEvery == 1)
	var superuser, bypassRLS bool
	err := f.api.DB.QueryRow(ctx, "SELECT rolsuper,rolbypassrls FROM pg_roles WHERE rolname=current_user").Scan(&superuser, &bypassRLS)
	check(err == nil && !superuser && !bypassRLS)
	fileService := storage.Service{DB: f.api.DB, Pager: platform.Pager{Key: f.api.Config.CursorKey}}
	detailService := storage.Service{DB: f.api.DB, Pager: platform.Pager{Key: f.api.Config.CursorKey}}
	p := f.createProject("176 projection primary", []string{f.bob})
	other := f.createProject("176 projection secondary", nil)
	closed := f.createProject("176 projection archived", nil)
	exec("UPDATE project_members SET project_role='viewer' WHERE org_id=$1 AND project_id=$2 AND user_id=$3", f.org, p.ID, f.bob)
	companyRoot := core.NewID()
	exec("INSERT INTO folders(id,org_id,root_scope,name,name_key,classification,state,creator_id) VALUES($1,$2,'company','176-company','176-company','internal','active',$3)", companyRoot, f.org, f.alice)
	exec("INSERT INTO storage_epochs(org_id,epoch,active_primary,changed_by,fence_evidence) VALUES($1,1,'oss',$2,'metadata-only measurement; not a cloud fence')", f.org, f.admin)
	groups := []struct {
		label    string
		project  *string
		count    int
		writable bool
	}{
		{"176-company", nil, 101, true}, {"176-project-primary", &p.ID, 101, true},
		{"176-project-secondary", &other.ID, 101, true}, {"176-project-archived", &closed.ID, 6, false},
	}
	seeds := []fileProjection176Seed{}
	for _, group := range groups {
		root := companyRoot
		classification := "internal"
		if group.project != nil {
			classification = "project_restricted"
			err = f.owner.QueryRow(ctx, "SELECT id FROM folders WHERE org_id=$1 AND project_id=$2 AND parent_id IS NULL", f.org, *group.project).Scan(&root)
			check(err == nil)
		}
		states := []string{"active"}
		if group.project != nil && *group.project == p.ID {
			states = append(states, "trashed")
		}
		for _, state := range states {
			for i := 0; i < group.count; i++ {
				var head *string
				if i%2 == 1 {
					id := core.NewID()
					head = &id
				}
				seeds = append(seeds, fileProjection176Seed{ID: core.NewID(), FolderID: root,
					Name: group.label + "-" + state + "-" + strconv.Itoa(i), Classification: classification, State: state,
					Head: head, Hold: []string{"none", "flag", "active", "expired", "released"}[i%5],
					UpdatedAt: time.Date(2025, 1, 1, 0, 0, 0, 0, time.UTC).Add(-time.Duration(i/3) * time.Second),
					ProjectID: group.project, Writable: group.writable})
			}
		}
	}
	// Set-based metadata seed; no hundreds of HTTP uploads or provider calls.
	raw, err := json.Marshal(seeds)
	check(err == nil)
	const seedRows = ` FROM jsonb_to_recordset($1::jsonb) AS s(id uuid,folder_id uuid,name text,classification text,state text,head uuid,hold text,updated_at timestamptz)`
	exec(`INSERT INTO files(id,org_id,folder_id,name,name_key,classification,state,creator_id,legal_hold,updated_at)
		SELECT s.id,$2,s.folder_id,s.name,s.name,s.classification,s.state,$3,s.hold='flag',s.updated_at`+seedRows, raw, f.org, f.alice)
	exec(`INSERT INTO file_versions(id,org_id,file_id,seq,object_key,provider_source_id,storage_epoch,size_bytes,sha256,media_type,source,author_id,executor_id,scan_state,availability,original_name)
		SELECT s.head,$2,s.id,1,'measurement176/'||s.head::text,'metadata-only',1,1,repeat('a',64),'application/octet-stream','measurement-only',$3,$3,'clean','available',s.name`+seedRows+` WHERE s.head IS NOT NULL`, raw, f.org, f.alice)
	exec(`UPDATE files f SET current_version_id=s.head`+seedRows+` WHERE f.org_id=$2 AND f.id=s.id`, raw, f.org)
	exec(`INSERT INTO retention_holds(id,org_id,file_id,kind,reason,owner_id,valid_until)
		SELECT gen_random_uuid(),$2,s.id,'legal','measurement-only',$3,CASE WHEN s.hold='expired' THEN timestamptz '2001-01-01 UTC' ELSE NULL END`+seedRows+` WHERE s.hold IN('active','expired','released')`, raw, f.org, f.alice)
	exec(`INSERT INTO retention_hold_releases(id,org_id,hold_id,released_by,reason)
		SELECT gen_random_uuid(),$2,h.id,$3,'measurement-only'`+seedRows+` JOIN retention_holds h ON h.org_id=$2 AND h.file_id=s.id WHERE s.hold='released'`, raw, f.org, f.alice)
	archiveProjectFixture(t, f, closed.ID) // Ordinary reviewed lifecycle, outside timing.
	sort.Slice(seeds, func(i, j int) bool {
		if seeds[i].UpdatedAt.Equal(seeds[j].UpdatedAt) {
			return seeds[i].ID > seeds[j].ID
		}
		return seeds[i].UpdatedAt.After(seeds[j].UpdatedAt)
	})
	// Independent seed/state/hold/head/project-write/viewer truth, also checked
	// against every capability from the original File(id), outside observed ctx.
	equalPage := func(page core.Page[storage.File], a core.Actor, want []fileProjection176Seed, at, size int, viewer bool) bool {
		end := min(at+size, len(want))
		if len(page.Items) != end-at || (page.NextCursor != nil) != (end < len(want)) {
			return false
		}
		for i, got := range page.Items {
			s := want[at+i]
			active, write := s.State == "active", s.Writable && !viewer
			held := s.Hold == "flag" || s.Hold == "active"
			capabilities := [6]bool{write && active, write && active, write && active && !held, write && !active, write && active && s.Head != nil, !viewer}
			detail, detailErr := detailService.File(ctx, a, s.ID)
			if detailErr != nil || got.ID != s.ID || detail.ID != s.ID || got.State != s.State || detail.State != s.State ||
				fileProjection176Capabilities(got) != capabilities || fileProjection176Capabilities(detail) != capabilities ||
				got.LegalHold != (s.Hold == "flag") || detail.LegalHold != got.LegalHold ||
				!reflect.DeepEqual(got.CurrentVersionID, s.Head) || !reflect.DeepEqual(detail.CurrentVersionID, s.Head) ||
				!reflect.DeepEqual(got.ProjectID, s.ProjectID) || !reflect.DeepEqual(detail.ProjectID, s.ProjectID) ||
				!got.UpdatedAt.Equal(s.UpdatedAt) || !detail.UpdatedAt.Equal(s.UpdatedAt) {
				return false
			}
		}
		return true
	}
	scenarios := []struct {
		name, scope, token string
		filter             storage.Filter
		viewer             bool
		sizes              []int
	}{
		{"empty", "company", f.aliceToken, storage.Filter{CompanyOnly: true, Query: "176-no-such-file", State: "active"}, false, []int{20, 100}},
		{"company_active", "company", f.aliceToken, storage.Filter{CompanyOnly: true, Query: "176-company", State: "active"}, false, []int{20, 100}},
		{"project_active", "same_project", f.aliceToken, storage.Filter{ProjectID: p.ID, State: "active"}, false, []int{20, 100}},
		{"projects_active", "multi_project", f.aliceToken, storage.Filter{Query: "176-project", State: "active"}, false, []int{20, 100}},
		{"project_trashed", "same_project", f.aliceToken, storage.Filter{ProjectID: p.ID, State: "trashed"}, false, []int{20, 100}},
		{"project_viewer", "same_project", f.bobToken, storage.Filter{ProjectID: p.ID, State: "active"}, true, []int{20, 100}},
		{"project_archived", "same_project", f.aliceToken, storage.Filter{ProjectID: closed.ID, State: "active"}, false, []int{20, 100}},
	}
	for _, scenario := range scenarios {
		want := []fileProjection176Seed{}
		for _, s := range seeds {
			if s.State != scenario.filter.State || (scenario.filter.CompanyOnly && s.ProjectID != nil) ||
				(scenario.filter.ProjectID != "" && (s.ProjectID == nil || *s.ProjectID != scenario.filter.ProjectID)) ||
				!strings.Contains(s.Name, scenario.filter.Query) {
				continue
			}
			want = append(want, s)
		}
		for _, size := range scenario.sizes {
			for repeat := 1; repeat <= 3; repeat++ {
				filter, at := scenario.filter, 0
				filter.Limit = size
				for _, label := range []string{"first", "next"} {
					a := authenticate(scenario.token) // Fresh actual session; never timed/cached.
					observedCtx, request := platform.ObserveRequestDatabase(ctx)
					started := time.Now()
					page, callErr := fileService.Files(observedCtx, a, filter)
					wall := time.Since(started).Nanoseconds()
					var clientSQL uint64
					for _, metric := range request.Snapshot() {
						if metric.Operation == "sql_client" {
							clientSQL = metric.Observed
						}
					}
					// Server-side can_access evaluations inside the list query are
					// not extra client round trips. Only sql_client.Observed counts.
					equal := callErr == nil && equalPage(page, a, want, at, size, scenario.viewer)
					record := fileProjection176Measurement{Kind: "file_projection", Scenario: scenario.name, ScopeClass: scenario.scope,
						State: filter.State, PageSize: size, Page: label, Repeat: repeat, WallNS: wall,
						SQLClientObserved: clientSQL, Rows: len(page.Items), OracleEqual: equal, HasNext: page.NextCursor != nil}
					encoded, marshalErr := json.Marshal(record)
					check(marshalErr == nil && len(encoded) <= 1024)
					t.Log("MEASUREMENT176 " + string(encoded))
					wantSQL := uint64(2) // Original list + one current-page projection; no parent filter.
					if len(page.Items) == 0 {
						wantSQL = 1
					}
					check(equal && clientSQL == wantSQL && wall > 0)
					if page.NextCursor == nil {
						break
					}
					filter.Cursor, at = *page.NextCursor, at+len(page.Items)
				}
			}
			// Complete independent ordered inventory, including every tail page;
			// do not call a short first page a requested-100 baseline.
			filter, at := scenario.filter, 0
			filter.Limit = size
			for {
				a := authenticate(scenario.token)
				page, callErr := fileService.Files(ctx, a, filter)
				check(callErr == nil && equalPage(page, a, want, at, size, scenario.viewer))
				at += len(page.Items)
				if page.NextCursor == nil {
					check(at == len(want))
					break
				}
				filter.Cursor = *page.NextCursor
			}
		}
	}
	// Warm the same service, then mutate only current DB facts. A new hold must
	// immediately suppress trash without changing the legacy legal_hold flag;
	// release and current viewer rights must likewise be observed next request.
	var currentSeed fileProjection176Seed
	for _, s := range seeds {
		if s.ProjectID != nil && *s.ProjectID == p.ID && s.State == "active" && s.Hold == "none" && s.Head != nil {
			currentSeed = s
		}
	}
	check(currentSeed.ID != "")
	exact := storage.Filter{ProjectID: p.ID, Query: currentSeed.Name, State: "active", Limit: 20}
	currentPage := func(want fileProjection176Seed, viewer bool) {
		t.Helper()
		for range 3 {
			a := authenticate(f.aliceToken)
			page, callErr := fileService.Files(ctx, a, exact)
			check(callErr == nil && equalPage(page, a, []fileProjection176Seed{want}, 0, 20, viewer))
		}
	}
	currentPage(currentSeed, false)
	holdID := core.NewID()
	exec("INSERT INTO retention_holds(id,org_id,file_id,kind,reason,owner_id) VALUES($1,$2,$3,'legal','fresh projection hold',$4)", holdID, f.org, currentSeed.ID, f.alice)
	currentSeed.Hold = "active"
	currentPage(currentSeed, false)
	exec("INSERT INTO retention_hold_releases(id,org_id,hold_id,released_by,reason) VALUES($1,$2,$3,$4,'fresh projection release')", core.NewID(), f.org, holdID, f.alice)
	currentSeed.Hold = "released"
	currentPage(currentSeed, false)
	// Preserve the exact owner role after the check so the ordinary membership
	// removal below still exercises its original service/session invalidation.
	var originalRole string
	err = f.owner.QueryRow(ctx, "SELECT project_role FROM project_members WHERE org_id=$1 AND project_id=$2 AND user_id=$3", f.org, p.ID, f.alice).Scan(&originalRole)
	check(err == nil)
	exec("UPDATE project_members SET project_role='viewer' WHERE org_id=$1 AND project_id=$2 AND user_id=$3", f.org, p.ID, f.alice)
	currentPage(currentSeed, true)
	exec("UPDATE project_members SET project_role=$4 WHERE org_id=$1 AND project_id=$2 AND user_id=$3", f.org, p.ID, f.alice, originalRole)
	currentPage(currentSeed, false)

	// Ordinary membership removal invalidates sessions and old cursor binding;
	// reauthentication must hide the exact formerly visible project and detail.
	before := authenticate(f.bobToken)
	page, err := fileService.Files(ctx, before, storage.Filter{ProjectID: p.ID, Limit: 20})
	check(err == nil && len(page.Items) == 20 && page.NextCursor != nil)
	oldCursor, oldID := *page.NextCursor, page.Items[0].ID
	rec, _ := f.request("POST", "/v1/projects/"+p.ID+"/members", f.aliceToken, core.NewID(),
		map[string]any{"expected_version": p.Version, "user_id": f.bob, "action": "remove", "reason": "measurement-only current-authority check"}, nil)
	check(rec.Code == 200)
	_, err = f.api.Identity.Authenticate(ctx, f.bobToken)
	check(err != nil && core.PublicError(err).Code == "UNAUTHENTICATED")
	freshToken := f.login("bob", "android").AccessToken
	fresh := authenticate(freshToken)
	check(fresh.AuthVersion != before.AuthVersion && fresh.OrgAuthVersion != before.OrgAuthVersion)
	_, err = fileService.Files(ctx, fresh, storage.Filter{ProjectID: p.ID, Limit: 20, Cursor: oldCursor})
	check(err != nil && core.PublicError(err).Code == "INVALID_CURSOR")
	revoked, err := fileService.Files(ctx, authenticate(freshToken), storage.Filter{ProjectID: p.ID, Limit: 100})
	check(err == nil && len(revoked.Items) == 0 && revoked.NextCursor == nil)
	_, err = detailService.File(ctx, authenticate(freshToken), oldID)
	check(err != nil && core.PublicError(err).Status == 404)
	var remaining int
	err = f.owner.QueryRow(ctx, "SELECT count(*) FROM files f JOIN folders d ON d.org_id=f.org_id AND d.id=f.folder_id WHERE f.org_id=$1 AND d.project_id=$2", f.org, p.ID).Scan(&remaining)
	check(err == nil && remaining == 202) // Hiding is authorization, not deletion.
}
