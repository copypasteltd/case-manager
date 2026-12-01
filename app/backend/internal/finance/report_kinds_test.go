package finance

import (
	"bytes"
	"context"
	"encoding/csv"
	"encoding/json"
	"strings"
	"testing"
	"time"

	"copypaste.hk/platform/internal/core"
)

func TestReportKindsQueryAndSourceContract(t *testing.T) {
	for _, kind := range []string{"incurred", "cash", "forecast", "amortization"} {
		t.Run(kind, func(t *testing.T) {
			query := ReportQuery{Kind: kind, From: "2025-01-01", To: "2025-04-01"}
			if !validReportKind(kind) || !validReportKindFilter(kind) || query.Validate() != nil {
				t.Fatalf("legal report kind rejected: %q", kind)
			}
			statement, alias, err := reportSourceStatement(query)
			if err != nil || statement == "" || alias == "" {
				t.Fatalf("legal kind has no source dispatch: %q %v", kind, err)
			}
		})
	}
	if validReportKind("") || !validReportKindFilter("") {
		t.Fatal("only export history may omit its kind")
	}
}

func TestReportKindsRejectNoncanonicalValuesBeforeDatabaseAccess(t *testing.T) {
	service := &Service{}
	for _, kind := range []string{"", "cost", "payment", "all", "Amortization", "AMORTIZATION", " amortization", "amortization ", "amortisation", "cash,forecast", "amortization\x00", "cash' OR true--"} {
		t.Run(kind, func(t *testing.T) {
			query := ReportQuery{Kind: kind, From: "2025-01-01", To: "2025-04-01"}
			if validReportKind(kind) || query.Validate() == nil {
				t.Fatalf("invalid report kind accepted: %q", kind)
			}
			if _, _, err := reportSourceStatement(query); err == nil {
				t.Fatal("invalid kind acquired a source statement")
			}
			if _, err := reportSummary(context.Background(), nil, core.Actor{}, query); err == nil {
				t.Fatal("invalid kind acquired a null summary")
			}
			if _, err := service.CreateReportExport(context.Background(), core.Command{}, ReportExportCreate{Filters: query, Reason: "synthetic invalid kind"}); core.PublicError(err).Status != 422 {
				t.Fatalf("invalid export reached database: %v", err)
			}
			if _, err := service.FinancialReport(context.Background(), core.Actor{}, query, "", 20); core.PublicError(err).Status != 422 {
				t.Fatalf("invalid report reached database: %v", err)
			}
			if _, err := service.ReportOptions(context.Background(), core.Actor{}, query, "category", "", "", 20); core.PublicError(err).Status != 422 {
				t.Fatalf("invalid options reached database: %v", err)
			}
			if kind != "" {
				if validReportKindFilter(kind) {
					t.Fatal("noncanonical export history kind accepted")
				}
				if _, err := service.ReportExports(context.Background(), core.Actor{}, kind, "", "", 20); core.PublicError(err).Status != 422 {
					t.Fatalf("invalid history reached database: %v", err)
				}
			}
		})
	}
}

func TestReportKindsRetainDateAndFilterValidation(t *testing.T) {
	id := "00000000-0000-4000-8000-000000000001"
	badID := "not-an-id"
	cases := []struct {
		name   string
		change func(*ReportQuery)
	}{
		{"invalid_from", func(q *ReportQuery) { q.From = "2025-02-30" }},
		{"invalid_to", func(q *ReportQuery) { q.To = "2025-13-01" }},
		{"empty_interval", func(q *ReportQuery) { q.To = q.From }},
		{"reversed_interval", func(q *ReportQuery) { q.To = "2024-12-31" }},
		{"over_366_days", func(q *ReportQuery) { q.To = "2026-01-03" }},
		{"lowercase_currency", func(q *ReportQuery) { q.Currency = "hkd" }},
		{"long_category", func(q *ReportQuery) { q.Category = strings.Repeat("界", 51) }},
		{"long_query", func(q *ReportQuery) { q.Query = strings.Repeat("界", 201) }},
		{"nul_category", func(q *ReportQuery) { q.Category = "software\x00" }},
		{"nul_query", func(q *ReportQuery) { q.Query = "source\x00" }},
		{"mixed_scope", func(q *ReportQuery) { q.CompanyOnly = true }},
		{"invalid_project", func(q *ReportQuery) { q.ProjectID = &badID }},
		{"invalid_supplier", func(q *ReportQuery) { q.SupplierID = &badID }},
		{"invalid_owner", func(q *ReportQuery) { q.OwnerID = &badID }},
		{"invalid_fx_book", func(q *ReportQuery) { q.FXBookID = &badID }},
	}
	for _, kind := range []string{"incurred", "cash", "forecast", "amortization"} {
		for _, item := range cases {
			t.Run(kind+"/"+item.name, func(t *testing.T) {
				query := ReportQuery{Kind: kind, From: "2025-01-01", To: "2025-04-01", Currency: "HKD", ProjectID: &id, SupplierID: &id, OwnerID: &id, FXBookID: &id}
				if err := query.Validate(); err != nil {
					t.Fatal("invalid positive fixture", err)
				}
				item.change(&query)
				if err := query.Validate(); err == nil {
					t.Fatal("invalid filter was silently ignored")
				}
			})
		}
	}
}

func TestReportKindsCSVShapesAndCanonicalBytes(t *testing.T) {
	ptr := func(v string) *string { return &v }
	for _, item := range []struct {
		kind, source, entry string
		columns             int
	}{{"incurred", "cost", "expense", 23}, {"cash", "payment", "payment", 23}, {"forecast", "subscription_period", "forecast", 23}, {"amortization", "cost_amortization", "amortization", 31}} {
		t.Run(item.kind, func(t *testing.T) {
			row := ReportSource{ID: "source", ResourceID: "resource", RevisionID: "revision", Version: 1, SourceType: item.source, EntryKind: item.entry, Title: " =synthetic()", From: "2025-01-31", State: "confirmed", Currency: ptr("HKD"), OriginalAmount: ptr("100.000000"), ContributionAmount: ptr("33.330000"), Category: "software", CreatedAt: time.Date(2025, 1, 1, 0, 0, 0, 0, time.UTC), Timezone: "Asia/Hong_Kong"}
			if item.kind == "amortization" {
				row.Amortization = &AmortizationEvidence{PlanID: "plan", PlanVersion: 1, PlanSHA256: strings.Repeat("a", 64), Sequence: 1, Method: "monthly_equal", ServiceFrom: "2025-01-01", ServiceTo: "2025-02-01", OriginalDate: "2025-01-31"}
			}
			snapshot := reportSnapshot{Protocol: 1, Report: ReportPage{Filters: ReportQuery{Kind: item.kind, From: "2025-01-01", To: "2025-04-01"}, Scope: "authorized_records_only", Summary: json.RawMessage("{\"b\":2,\"a\":1}"), Items: []ReportSource{row}}}
			content, err := reportCSV(snapshot)
			if err != nil {
				t.Fatal(err)
			}
			rows, err := csv.NewReader(bytes.NewReader(bytes.TrimPrefix(content, []byte{0xef, 0xbb, 0xbf}))).ReadAll()
			if err != nil || len(rows) != 8 || len(rows[0]) != item.columns {
				t.Fatalf("CSV shape changed: rows=%d, error=%v", len(rows), err)
			}
			for _, csvRow := range rows[1:] {
				if csvRow[1] != item.kind {
					t.Fatal("CSV did not retain its exact kind")
				}
			}
			last := rows[len(rows)-1]
			if last[2] != item.source || last[9] != "' =synthetic()" || last[14] != "33.330000" {
				t.Fatalf("source kind, text safety or exact decimals changed: %#v", last)
			}
			if item.kind == "amortization" && (last[23] != "plan" || last[24] != "1" || last[25] != strings.Repeat("a", 64)) {
				t.Fatal("amortization CSV lost the exact plan evidence")
			}
			snapshot.Report.Summary = json.RawMessage("{ \"a\" : 1, \"b\" : 2 }")
			canonical, err := reportCSV(snapshot)
			if err != nil || !bytes.Equal(content, canonical) || core.Digest(content) != core.Digest(canonical) {
				t.Fatal("JSON formatting rewrote immutable CSV bytes", err)
			}
			if item.kind == "amortization" {
				snapshot.Report.Items[0].Amortization = nil
				if _, err := reportCSV(snapshot); core.PublicError(err).Code != "AMORTIZATION_SOURCE_MISSING" {
					t.Fatal("amortization CSV accepted missing plan evidence", err)
				}
			}
		})
	}
}
