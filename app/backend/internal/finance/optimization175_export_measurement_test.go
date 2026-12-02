package finance

import (
	"bytes"
	"crypto/sha256"
	"encoding/json"
	"fmt"
	"strings"
	"testing"
	"time"

	"copypaste.hk/platform/internal/core"
)

// Increment 175 / C175-02 is measurement only. These fixtures call the real
// same-package renderer, but do not open a database, exercise HTTP authority, or
// stand in for the existing current-authority/expiry/source-guard regressions.
// Benchmark ns/op is elapsed wall time, not CPU time or a latency percentile.
// The root runner may use -benchtime=1x: one Download op visits every chunk.

// Hand-authored wire bytes, not output captured from reportCSV/csvText or a
// second CSV renderer. The fixed digest commits the BOM, every CRLF, CSV quotes,
// formula guards, UTF-8 text, empty cells and exact decimal-string spelling.
const optimization175CSVGolden = "\xef\xbb\xbf" +
	"section,report_kind,source_type,source_id,resource_id,revision_id,version,period_start,period_end,title,state,entry_kind,currency,original_amount,contribution_amount,category,supplier_id,owner_id,project_id,created_at,metadata_key,metadata_value,timezone\r\n" +
	"metadata,incurred,,,,,,,,,,,,,,,,,,,protocol,1,\r\n" +
	"metadata,incurred,,,,,,,,,,,,,,,,,,,scope,authorized_records_only,\r\n" +
	"metadata,incurred,,,,,,,,,,,,,,,,,,,filters,\"{\"\"category\"\":\"\"\"\",\"\"company_only\"\":false,\"\"currency\"\":\"\"HKD\"\",\"\"from\"\":\"\"2026-01-01\"\",\"\"kind\"\":\"\"incurred\"\",\"\"owner_id\"\":null,\"\"project_id\"\":null,\"\"q\"\":\"\"\"\",\"\"supplier_id\"\":null,\"\"to\"\":\"\"2026-02-01\"\"}\",\r\n" +
	"metadata,incurred,,,,,,,,,,,,,,,,,,,summary,\"{\"\"as_of\"\":\"\"2026-01-02T03:04:05Z\"\",\"\"fx_coverage\"\":\"\"unconfigured\"\",\"\"text\"\":\"\"synthetic\"\"}\",\r\n" +
	"metadata,incurred,,,,,,,,,,,,,,,,,,,amount_encoding,decimal strings; import amount columns as text,\r\n" +
	"metadata,incurred,,,,,,,,,,,,,,,,,,,source_rows,2,\r\n" +
	"source,incurred,cost,row-1,cost-1,rev-1,7,2026-01-02,,\"' =1+2,\"\"quoted\"\"\r\nnext\",confirmed,expense,HKD,99999999999999.999999,-1000.000001,'\t@SUM(1),,synthetic-owner,,2026-01-02T03:04:05.123456789Z,,,Asia/Hong_Kong\r\n" +
	"source,incurred,cost,row-2,cost-2,rev-2,1,2026-01-03,2026-01-04,\"literal,plain \"\"text\"\"\",draft,expense,,,,普通text,synthetic-supplier,synthetic-owner,synthetic-project,0001-01-01T00:00:00Z,,,UTC\r\n"

const optimization175CSVGoldenBytes = 1332
const optimization175CSVGoldenSHA256 = "d361bdfce714ca6b59b23f11712e2cce12a5ef498f256885efdcaac1f876fd08"
const optimization175CSVMaxFixtureRows = 16384

func optimization175CSVString(value string) *string { return &value }

func optimization175CSVGoldenSnapshot() reportSnapshot {
	return reportSnapshot{
		Protocol: 1,
		Report: ReportPage{
			Filters: ReportQuery{Kind: "incurred", From: "2026-01-01", To: "2026-02-01", Currency: "HKD"},
			Scope: "authorized_records_only",
			Summary: json.RawMessage("{ \"text\" : \"synthetic\", \"fx_coverage\" : \"unconfigured\", \"as_of\" : \"2026-01-02T03:04:05Z\" }"),
			Items: []ReportSource{
				{
					SourceType: "cost", ID: "row-1", ResourceID: "cost-1", RevisionID: "rev-1", Version: 7,
					From: "2026-01-02", Title: " =1+2,\"quoted\"\nnext", State: "confirmed", EntryKind: "expense",
					Currency: optimization175CSVString("HKD"), OriginalAmount: optimization175CSVString("99999999999999.999999"),
					ContributionAmount: optimization175CSVString("-1000.000001"), Category: "\t@SUM(1)",
					OwnerID: "synthetic-owner", CreatedAt: time.Date(2026, 1, 2, 11, 4, 5, 123456789, time.FixedZone("synthetic-UTC+8", 8*60*60)),
					Timezone: "Asia/Hong_Kong",
				},
				{
					SourceType: "cost", ID: "row-2", ResourceID: "cost-2", RevisionID: "rev-2", Version: 1,
					From: "2026-01-03", To: optimization175CSVString("2026-01-04"), Title: "literal,plain \"text\"",
					State: "draft", EntryKind: "expense", Category: "普通text", SupplierID: optimization175CSVString("synthetic-supplier"),
					OwnerID: "synthetic-owner", ProjectID: optimization175CSVString("synthetic-project"), Timezone: "UTC",
				},
			},
		},
		References: []reportReference{},
	}
}

func optimization175RequireCSVGolden(tb testing.TB) []byte {
	tb.Helper()
	want := []byte(optimization175CSVGolden)
	// SHA-256 is independently applied to the literal before consulting the
	// production digest helper. Neither expected bytes nor hash is learned
	// from reportCSV during a check or benchmark preparation.
	if len(want) != optimization175CSVGoldenBytes || fmt.Sprintf("%x", sha256.Sum256(want)) != optimization175CSVGoldenSHA256 {
		tb.Fatal("independently authored CSV golden identity changed")
	}
	got, err := reportCSV(optimization175CSVGoldenSnapshot())
	if err != nil {
		tb.Fatal(err)
	}
	if !bytes.Equal(got, want) || core.Digest(got) != optimization175CSVGoldenSHA256 {
		tb.Fatalf("literal CSV oracle mismatch: actual_bytes=%d actual_sha256=%s", len(got), core.Digest(got))
	}
	return got
}

func TestOptimization175CSVByteOracle(t *testing.T) {
	t.Run("LiteralBOMCRLFQuotingFormulaTextDecimals", func(t *testing.T) {
		optimization175RequireCSVGolden(t)
	})
	t.Run("IndependentTextGuardExpectations", func(t *testing.T) {
		for _, item := range []struct {
			name, input, want string
		}{
			{"equals", "=1+2", "'=1+2"},
			{"plus", "+1+2", "'+1+2"},
			{"minus_text", "-1+2", "'-1+2"},
			{"at", "@SUM(1)", "'@SUM(1)"},
			{"unicode_leading_space", "\u2003 +1", "'\u2003 +1"},
			{"tab", "literal\ttext", "'literal\ttext"},
			{"carriage_return", "literal\rtext", "'literal\rtext"},
			{"ordinary_text", "plain 00123.450000", "plain 00123.450000"},
			{"embedded_operator", "plain+text", "plain+text"},
			{"empty", "", ""},
		} {
			t.Run(item.name, func(t *testing.T) {
				if got := csvText(item.input); got != item.want {
					t.Fatal("independent literal text-guard oracle mismatch")
				}
			})
		}
	})
	t.Run("ChunkReassemblyAndTamperRejection", func(t *testing.T) {
		// This exact size has a final 37-byte slice at ALL three boundaries;
		// it is independent of the exact-MiB throughput fixtures below.
		fixture := optimization175PrepareCSVFixture(t, (512<<10)+37)
		for _, chunkBytes := range []int{64 << 10, 128 << 10, 512 << 10} {
			t.Run(fmt.Sprintf("Chunk%dKiB", chunkBytes>>10), func(t *testing.T) {
				chunks := optimization175CSVChunks(fixture.csv, chunkBytes)
				if len(chunks[len(chunks)-1].data) != 37 {
					t.Fatal("final chunk must contain exactly 37 encoded bytes")
				}
				rebuilt, err := optimization175ReassembleCSV(chunks, len(fixture.csv), fixture.csvSHA256)
				if err != nil || !bytes.Equal(rebuilt, fixture.csv) || core.Digest(rebuilt) != fixture.csvSHA256 {
					t.Fatal("pure byte reassembly changed full CSV identity")
				}
				changed := append([]optimization175CSVChunk(nil), chunks...)
				changed[0].data = append([]byte(nil), chunks[0].data...)
				changed[0].data[len(changed[0].data)/2] ^= 1
				if _, err = optimization175ReassembleCSV(changed, len(fixture.csv), fixture.csvSHA256); err == nil {
					t.Fatal("pure chunk-hash oracle accepted a changed byte")
				}
				// Even replacing the per-chunk hash cannot bypass the separately
				// pinned full-file identity. This is NOT a PG authority assertion.
				changed[0].sha256 = core.Digest(changed[0].data)
				if _, err = optimization175ReassembleCSV(changed, len(fixture.csv), fixture.csvSHA256); err == nil {
					t.Fatal("pure full-hash oracle accepted a changed byte")
				}
				if _, err = optimization175ReassembleCSV(chunks[:len(chunks)-1], len(fixture.csv), fixture.csvSHA256); err == nil {
					t.Fatal("pure length oracle accepted missing tail bytes")
				}
			})
		}
	})
}

type optimization175CSVFixture struct {
	snapshot       reportSnapshot
	snapshotJSON   []byte
	csv            []byte
	snapshotSHA256 string
	csvSHA256      string
}

// Padding uses UTF-8 text, not giant decimal strings, fake identifiers, hidden
// metadata blobs, or a single multi-MiB title. All titles stay <=200 runes and
// categories <=50 runes. A 1/8/16MiB fixture uses 1024/8192/16384 source rows.
// reportCSV itself enforces no row ceiling. The worker currently checks 50000
// rows, 16MiB CSV and 30MiB JSON; a normal query page's 100-row limit is separate.
// These are direct synthetic renderer inputs, NOT evidence that SQL authorized
// those rows or that a persisted production snapshot of this size was produced.
func optimization175PrepareCSVFixture(tb testing.TB, targetBytes int) optimization175CSVFixture {
	tb.Helper()
	if targetBytes < 64<<10 || targetBytes > ReportExportMaxBytes {
		tb.Fatal("synthetic encoded-CSV target is outside the export byte cap")
	}
	rows := (targetBytes + (1 << 10) - 1) / (1 << 10)
	if rows > optimization175CSVMaxFixtureRows || rows > ReportExportMaxRows {
		tb.Fatal("synthetic source-row budget exceeded")
	}
	const title = "synthetic-"
	const category = "measurement"
	snapshot := reportSnapshot{
		Protocol: 1,
		Report: ReportPage{
			Filters: ReportQuery{Kind: "incurred", From: "2026-01-01", To: "2026-02-01", Currency: "HKD"},
			Scope: "authorized_records_only",
			Summary: json.RawMessage("{\"as_of\":\"2026-01-02T03:04:05Z\",\"kind\":\"incurred\",\"timezone\":\"Asia/Hong_Kong\",\"totals\":[]}"),
			Items: make([]ReportSource, rows),
		},
		References: make([]reportReference, rows),
	}
	currency := "HKD"
	original := "99999999999999.999999"
	contribution := "-1000.000001"
	supplier := "17520000-0000-4000-8000-000000000001"
	owner := "17530000-0000-4000-8000-000000000001"
	project := "17540000-0000-4000-8000-000000000001"
	at := time.Date(2026, 1, 2, 3, 4, 5, 0, time.UTC)
	for i := range snapshot.Report.Items {
		id := fmt.Sprintf("17500000-0000-4000-8000-%012x", i+1)
		revision := fmt.Sprintf("17510000-0000-4000-8000-%012x", i+1)
		snapshot.Report.Items[i] = ReportSource{
			SourceType: "cost", ID: id, ResourceID: id, RevisionID: revision, Version: 1,
			Title: title, From: "2026-01-02", State: "confirmed", EntryKind: "expense",
			Currency: &currency, OriginalAmount: &original, ContributionAmount: &contribution,
			Category: category, SupplierID: &supplier, OwnerID: owner, ProjectID: &project,
			CreatedAt: at, Timezone: "Asia/Hong_Kong",
		}
		snapshot.References[i] = reportReference{Kind: "cost", ID: id, RevisionID: revision}
	}
	baseline, err := reportCSV(snapshot)
	if err != nil {
		tb.Fatal(err)
	}
	remaining := targetBytes - len(baseline)
	titleBudget := 3 * (200 - len([]rune(title)))
	categoryBudget := 3 * (50 - len([]rune(category)))
	if remaining < 0 || remaining > rows*(titleBudget+categoryBudget) {
		tb.Fatal("encoded size cannot fit the bounded synthetic text padding")
	}
	// Size preparation and calibration only; benchmark callers stop their
	// timers before reaching this helper. New text needs no CSV escaping, so
	// every added UTF-8 byte contributes exactly one encoded output byte.
	for i := range snapshot.Report.Items {
		row := &snapshot.Report.Items[i]
		n := min(remaining, titleBudget)
		row.Title += optimization175CSVPadding(n)
		remaining -= n
		n = min(remaining, categoryBudget)
		row.Category += optimization175CSVPadding(n)
		remaining -= n
		if len([]rune(row.Title)) > 200 || len([]rune(row.Category)) > 50 {
			tb.Fatal("synthetic text padding exceeded source field bounds")
		}
	}
	content, err := reportCSV(snapshot)
	if err != nil {
		tb.Fatal(err)
	}
	if remaining != 0 || len(content) != targetBytes || len(content) > ReportExportMaxBytes {
		tb.Fatal("actual encoded CSV size missed its exact bounded target")
	}
	raw, err := json.Marshal(snapshot)
	if err != nil {
		tb.Fatal(err)
	}
	if len(raw) > 30<<20 {
		tb.Fatal("synthetic JSON snapshot exceeds the unchanged worker bound")
	}
	fixture := optimization175CSVFixture{
		snapshot: snapshot, snapshotJSON: raw, csv: content,
		snapshotSHA256: core.Digest(raw), csvSHA256: core.Digest(content),
	}
	decoded, err := optimization175RebuildCSV(fixture)
	if err != nil || !bytes.Equal(decoded, content) {
		tb.Fatal("synthetic JSON-decode/render preflight changed CSV bytes")
	}
	return fixture
}

func optimization175CSVPadding(size int) string {
	text := strings.Repeat("测", size/3)
	switch size % 3 {
	case 1:
		text += "x"
	case 2:
		text += "é"
	}
	return text
}

type optimization175CSVChunk struct {
	offset int
	data   []byte
	sha256 string
}

func optimization175CSVChunks(content []byte, chunkBytes int) []optimization175CSVChunk {
	chunks := make([]optimization175CSVChunk, 0, (len(content)+chunkBytes-1)/chunkBytes)
	for offset := 0; offset < len(content); offset += chunkBytes {
		part := content[offset:min(offset+chunkBytes, len(content))]
		chunks = append(chunks, optimization175CSVChunk{offset: offset, data: part, sha256: core.Digest(part)})
	}
	return chunks
}

// This is deliberately a byte/hash oracle, not a mock of authorization checks.
func optimization175ReassembleCSV(chunks []optimization175CSVChunk, length int, hash string) ([]byte, error) {
	if length < 1 || length > ReportExportMaxBytes {
		return nil, fmt.Errorf("synthetic full CSV length outside cap")
	}
	out := make([]byte, 0, length)
	for _, chunk := range chunks {
		if chunk.offset != len(out) || len(chunk.data) == 0 || len(chunk.data) > 512<<10 || len(out)+len(chunk.data) > length || core.Digest(chunk.data) != chunk.sha256 {
			return nil, fmt.Errorf("synthetic chunk byte oracle rejected input")
		}
		out = append(out, chunk.data...)
	}
	if len(out) != length || core.Digest(out) != hash {
		return nil, fmt.Errorf("synthetic full CSV byte oracle rejected input")
	}
	return out, nil
}

// Reproduce only loadReportSnapshot + DownloadReportExport's pure CPU/heap
// stages: full raw-JSON hash, fresh JSON decode, real full CSV render, full CSV
// length/hash/cap checks. No transaction, authorization, network or storage cost
// is included. The download benchmark calls this anew for EVERY chunk request.
func optimization175RebuildCSV(fixture optimization175CSVFixture) ([]byte, error) {
	if core.Digest(fixture.snapshotJSON) != fixture.snapshotSHA256 {
		return nil, fmt.Errorf("synthetic snapshot hash mismatch")
	}
	var snapshot reportSnapshot
	if err := json.Unmarshal(fixture.snapshotJSON, &snapshot); err != nil {
		return nil, err
	}
	if snapshot.Protocol != 1 || snapshot.Report.Scope != "authorized_records_only" {
		return nil, fmt.Errorf("synthetic snapshot protocol mismatch")
	}
	content, err := reportCSV(snapshot)
	if err != nil {
		return nil, err
	}
	if len(content) != len(fixture.csv) || core.Digest(content) != fixture.csvSHA256 || len(content) > ReportExportMaxBytes {
		return nil, fmt.Errorf("synthetic CSV hash/length mismatch")
	}
	return content, nil
}

// Logical byte accounting, not an allocator/CPU counter: raw JSON hash + decode
// each consume the whole JSON; render + CSV hash each process the whole encoded
// CSV. A chunked download adds each slice's hash input once over the full file.
func optimization175CSVFullProcessedBytes(fixture optimization175CSVFixture, renderCalls int, chunkHashBytes int) int64 {
	return int64(renderCalls)*(2*int64(len(fixture.snapshotJSON))+2*int64(len(fixture.csv))) + int64(chunkHashBytes)
}

func TestOptimization175CSVMeasurement(t *testing.T) {
	optimization175RequireCSVGolden(t)
	for _, targetBytes := range []int{1 << 20, 8 << 20, 16 << 20} {
		t.Run(fmt.Sprintf("%dMiB", targetBytes>>20), func(t *testing.T) {
			fixture := optimization175PrepareCSVFixture(t, targetBytes)
			for _, chunkBytes := range []int{64 << 10, 128 << 10, 512 << 10} {
				chunks := optimization175CSVChunks(fixture.csv, chunkBytes)
				rebuilt, err := optimization175ReassembleCSV(chunks, len(fixture.csv), fixture.csvSHA256)
				if err != nil || !bytes.Equal(rebuilt, fixture.csv) {
					t.Fatal("exact-size fixture failed pure byte reassembly")
				}
				// Counts and hashes only: no business text/identifiers, credentials,
				// timings, PG-authority claims or claimed performance improvement.
				record := struct {
					Measurement                   string `json:"measurement"`
					TargetBytes                   int    `json:"target_bytes"`
					ActualEncodedBytes            int    `json:"actual_encoded_bytes"`
					SnapshotJSONBytes             int    `json:"snapshot_json_bytes"`
					SourceRows                    int    `json:"source_rows"`
					SnapshotSHA256                string `json:"snapshot_sha256"`
					CSVSHA256                     string `json:"csv_sha256"`
					ChunkBytes                    int    `json:"chunk_bytes"`
					ChunkCount                    int    `json:"chunk_count"`
					LastChunkBytes                int    `json:"last_chunk_bytes"`
					RenderCallsPerDownload        int    `json:"render_calls_per_download"`
					FullProcessedBytesPerDownload int64  `json:"full_processed_bytes_per_download"`
				}{
					Measurement: "finance_csv", TargetBytes: targetBytes, ActualEncodedBytes: len(fixture.csv),
					SnapshotJSONBytes: len(fixture.snapshotJSON), SourceRows: len(fixture.snapshot.Report.Items),
					SnapshotSHA256: fixture.snapshotSHA256, CSVSHA256: fixture.csvSHA256,
					ChunkBytes: chunkBytes, ChunkCount: len(chunks), LastChunkBytes: len(chunks[len(chunks)-1].data),
					RenderCallsPerDownload: len(chunks),
					FullProcessedBytesPerDownload: optimization175CSVFullProcessedBytes(fixture, len(chunks), len(fixture.csv)),
				}
				encoded, err := json.Marshal(record)
				if err != nil {
					t.Fatal(err)
				}
				t.Logf("MEASUREMENT175 %s", encoded)
			}
		})
	}
}

var optimization175CSVBytesSink []byte
var optimization175CSVHashSink string
var optimization175CSVRowsSink int

func optimization175CSVBenchmarkMetrics(b *testing.B, renderCalls, chunks int, processedBytes int64) {
	b.ReportMetric(float64(renderCalls), "rendercalls/op")
	b.ReportMetric(float64(chunks), "chunks/op")
	b.ReportMetric(float64(processedBytes), "fullprocessedbytes/op")
}

func BenchmarkOptimization175CSVRebuild(b *testing.B) {
	b.StopTimer()
	optimization175RequireCSVGolden(b)
	for _, targetBytes := range []int{1 << 20, 8 << 20, 16 << 20} {
		b.Run(fmt.Sprintf("%dMiB", targetBytes>>20), func(b *testing.B) {
			b.StopTimer()
			fixture := optimization175PrepareCSVFixture(b, targetBytes)
			b.Run("Full", func(b *testing.B) {
				b.StopTimer()
				b.ReportAllocs()
				b.SetBytes(int64(len(fixture.csv)))
				b.ResetTimer()
				b.StartTimer()
				for i := 0; i < b.N; i++ {
					content, err := optimization175RebuildCSV(fixture)
					if err != nil {
						b.Fatal(err)
					}
					optimization175CSVBytesSink = content
				}
				b.StopTimer()
				optimization175CSVBenchmarkMetrics(b, 1, 0, optimization175CSVFullProcessedBytes(fixture, 1, 0))
				optimization175CSVBytesSink = nil
			})
			b.Run("Render", func(b *testing.B) {
				b.StopTimer()
				b.ReportAllocs()
				b.SetBytes(int64(len(fixture.csv)))
				b.ResetTimer()
				b.StartTimer()
				for i := 0; i < b.N; i++ {
					content, err := reportCSV(fixture.snapshot)
					if err != nil {
						b.Fatal(err)
					}
					optimization175CSVBytesSink = content
				}
				b.StopTimer()
				optimization175CSVBenchmarkMetrics(b, 1, 0, int64(len(fixture.csv)))
				optimization175CSVBytesSink = nil
			})
			b.Run("SnapshotHash", func(b *testing.B) {
				b.StopTimer()
				b.ReportAllocs()
				b.SetBytes(int64(len(fixture.csv)))
				b.ResetTimer()
				b.StartTimer()
				for i := 0; i < b.N; i++ {
					optimization175CSVHashSink = core.Digest(fixture.snapshotJSON)
				}
				b.StopTimer()
				optimization175CSVBenchmarkMetrics(b, 0, 0, int64(len(fixture.snapshotJSON)))
			})
			b.Run("SnapshotDecode", func(b *testing.B) {
				b.StopTimer()
				b.ReportAllocs()
				b.SetBytes(int64(len(fixture.csv)))
				b.ResetTimer()
				b.StartTimer()
				for i := 0; i < b.N; i++ {
					var snapshot reportSnapshot
					if err := json.Unmarshal(fixture.snapshotJSON, &snapshot); err != nil {
						b.Fatal(err)
					}
					optimization175CSVRowsSink = len(snapshot.Report.Items)
				}
				b.StopTimer()
				optimization175CSVBenchmarkMetrics(b, 0, 0, int64(len(fixture.snapshotJSON)))
			})
			b.Run("FullHash", func(b *testing.B) {
				b.StopTimer()
				b.ReportAllocs()
				b.SetBytes(int64(len(fixture.csv)))
				b.ResetTimer()
				b.StartTimer()
				for i := 0; i < b.N; i++ {
					optimization175CSVHashSink = core.Digest(fixture.csv)
				}
				b.StopTimer()
				optimization175CSVBenchmarkMetrics(b, 0, 0, int64(len(fixture.csv)))
			})
		})
	}
}

// Each op covers a COMPLETE chunked download, not just the first/final sample.
// Every chunk rebuilds from raw JSON and validates the full CSV anew, matching
// the unchanged handler's CPU/heap sequence before slicing and chunk hashing.
// 16MiB/64KiB is the largest bounded case: 256 rebuilds/op. SetBytes reports
// actual delivered CSV bytes; fullprocessedbytes/op discloses amplification.
// Preparation, size calibration, expected chunk hashes and independent golden
// checks are outside every benchmark timer. Standard Go output is not replaced.
func BenchmarkOptimization175CSVDownload(b *testing.B) {
	b.StopTimer()
	optimization175RequireCSVGolden(b)
	for _, targetBytes := range []int{1 << 20, 8 << 20, 16 << 20} {
		b.Run(fmt.Sprintf("%dMiB", targetBytes>>20), func(b *testing.B) {
			b.StopTimer()
			fixture := optimization175PrepareCSVFixture(b, targetBytes)
			for _, chunkBytes := range []int{64 << 10, 128 << 10, 512 << 10} {
				b.Run(fmt.Sprintf("Chunk%dKiB", chunkBytes>>10), func(b *testing.B) {
					b.StopTimer()
					chunks := optimization175CSVChunks(fixture.csv, chunkBytes)
					b.ReportAllocs()
					b.SetBytes(int64(len(fixture.csv)))
					b.ResetTimer()
					b.StartTimer()
					for i := 0; i < b.N; i++ {
						for _, expected := range chunks {
							content, err := optimization175RebuildCSV(fixture)
							if err != nil {
								b.Fatal(err)
							}
							part := content[expected.offset:min(expected.offset+chunkBytes, len(content))]
							hash := core.Digest(part)
							if len(part) != len(expected.data) || hash != expected.sha256 {
								b.Fatal("synthetic chunk hash/length mismatch after full rebuild")
							}
							optimization175CSVHashSink = hash
						}
					}
					b.StopTimer()
					optimization175CSVBenchmarkMetrics(b, len(chunks), len(chunks), optimization175CSVFullProcessedBytes(fixture, len(chunks), len(fixture.csv)))
				})
			}
		})
	}
}
