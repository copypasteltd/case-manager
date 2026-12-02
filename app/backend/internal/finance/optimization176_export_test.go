package finance

import (
	"bytes"
	"context"
	"encoding/json"
	"fmt"
	"testing"
	"time"

	"copypaste.hk/platform/internal/core"
)

// Pure immutable byte reuse, not a substitute for actual PG/current-authority tests.
// Every measured call still hashes and decodes the exact full snapshot. Preparation,
// independent golden validation and warming are excluded from benchmark timers.
type optimization176CSVMeasurement struct {
	Measurement             string `json:"measurement"`
	Mode                    string `json:"mode"`
	Operation               string `json:"operation"`
	TargetBytes             int    `json:"target_bytes"`
	ActualEncodedBytes      int    `json:"actual_encoded_bytes"`
	SnapshotJSONBytes       int    `json:"snapshot_json_bytes"`
	SourceRows              int    `json:"source_rows"`
	SnapshotSHA256          string `json:"snapshot_sha256"`
	CSVSHA256               string `json:"csv_sha256"`
	ChunkBytes              int    `json:"chunk_bytes"`
	ChunkCount              int    `json:"chunk_count"`
	LastChunkBytes          int    `json:"last_chunk_bytes"`
	RenderCallsPerOp        uint64 `json:"render_calls_per_op"`
	ChunksPerOp             int    `json:"chunks_per_op"`
	FullProcessedBytesPerOp int64  `json:"full_processed_bytes_per_op"`
	CacheHits               uint64 `json:"cache_hits"`
	CacheMisses             uint64 `json:"cache_misses"`
	ResidentBytes           int64  `json:"resident_bytes"`
	InflightBytes           int64  `json:"inflight_bytes"`
	ActualRenderCalls       uint64 `json:"actual_render_calls"`
}
type optimization176CSVRun struct {
	fixture     optimization175CSVFixture
	cache       *reportContentCache
	token       reportContentToken
	renderCalls uint64
	processed   int64
}

func optimization176CSVPrepare(tb testing.TB, size int) *optimization176CSVRun {
	tb.Helper()
	f := optimization175PrepareCSVFixture(tb, size)
	return &optimization176CSVRun{fixture: f, cache: newReportContentCache(), token: reportContentToken{orgID: "17600000-0000-4000-8000-000000000001", exportID: "17600000-0000-4000-8000-000000000002", snapshotSHA: f.snapshotSHA256, csvSHA: f.csvSHA256, length: int64(len(f.csv)), expires: time.Now().Add(time.Hour)}}
}
func (r *optimization176CSVRun) call(ctx context.Context, offset, length int, full bool) ([]byte, error) {
	if core.Digest(r.fixture.snapshotJSON) != r.token.snapshotSHA {
		return nil, reportContentIntegrity()
	}
	var snapshot reportSnapshot
	if json.Unmarshal(r.fixture.snapshotJSON, &snapshot) != nil || snapshot.Protocol != 1 || snapshot.Report.Scope != "authorized_records_only" {
		return nil, reportContentIntegrity()
	}
	r.processed += 2 * int64(len(r.fixture.snapshotJSON))
	return r.cache.copyContent(ctx, r.token, func() ([]byte, error) {
		r.renderCalls++
		r.processed += 2 * int64(len(r.fixture.csv))
		return reportCSVWithLimit(snapshot, int(r.token.length))
	}, offset, length, full)
}
func (r *optimization176CSVRun) download(tb testing.TB, operation string) {
	tb.Helper()
	if operation == "full" {
		got, err := r.call(context.Background(), 0, 0, true)
		if err != nil || !bytes.Equal(got, r.fixture.csv) {
			tb.Fatal("validated full cache bytes differ from exact original renderer")
		}
		return
	}
	chunk := 64 << 10
	if operation == "chunk512" {
		chunk = 512 << 10
	}
	for offset := 0; offset < len(r.fixture.csv); offset += chunk {
		got, err := r.call(context.Background(), offset, chunk, false)
		want := r.fixture.csv[offset:min(offset+chunk, len(r.fixture.csv))]
		if err != nil || len(got) != len(want) || core.Digest(got) != core.Digest(want) {
			tb.Fatal("validated range differs from original bytes")
		}
		r.processed += int64(len(got)) // the original chunk response hash input
	}
}
func (r *optimization176CSVRun) warm(tb testing.TB) {
	tb.Helper()
	r.download(tb, "full")
	r.renderCalls = 0
	r.processed = 0
}
func TestOptimization176CSVCacheGolden(t *testing.T) {
	f := optimization175CSVGoldenSnapshot()
	raw, err := json.Marshal(f)
	if err != nil {
		t.Fatal("golden snapshot unavailable")
	}
	literal := []byte(optimization175CSVGolden)
	r := &optimization176CSVRun{fixture: optimization175CSVFixture{snapshot: f, snapshotJSON: raw, csv: literal, snapshotSHA256: core.Digest(raw), csvSHA256: optimization175CSVGoldenSHA256}, cache: newReportContentCache(), token: reportContentToken{orgID: "golden-org", exportID: "golden-export", snapshotSHA: core.Digest(raw), csvSHA: optimization175CSVGoldenSHA256, length: int64(len(literal)), expires: time.Now().Add(time.Hour)}}
	for _, op := range []string{"full", "chunk64", "chunk512"} {
		r.download(t, op)
	}
	if r.renderCalls != 1 {
		t.Fatal("golden cache did not reuse a single validated generation")
	}
}
func TestOptimization176CSVCacheMeasurement(t *testing.T) {
	for _, size := range []int{1 << 20, 8 << 20, 16 << 20} {
		for _, mode := range []string{"cold", "warm"} {
			for _, op := range []string{"full", "chunk64", "chunk512"} {
				r := optimization176CSVPrepare(t, size)
				if mode == "warm" {
					r.warm(t)
				}
				before := r.cache.stats()
				r.download(t, op)
				after := r.cache.stats()
				chunk, count, last := 0, 0, 0
				if op != "full" {
					chunk = 64 << 10
					if op == "chunk512" {
						chunk = 512 << 10
					}
					count = (size + chunk - 1) / chunk
					last = size - (count-1)*chunk
				}
				wantRenders := uint64(1)
				if mode == "warm" {
					wantRenders = 0
				}
				if r.renderCalls != wantRenders || after.renderCalls-before.renderCalls != r.renderCalls || after.inflightBytes != 0 || after.residentBytes > reportCacheResidentBytes {
					t.Fatal("cache measurement counter or resource invariant failed")
				}
				m := optimization176CSVMeasurement{Measurement: "finance_csv_cache", Mode: mode, Operation: op, TargetBytes: size, ActualEncodedBytes: len(r.fixture.csv), SnapshotJSONBytes: len(r.fixture.snapshotJSON), SourceRows: len(r.fixture.snapshot.Report.Items), SnapshotSHA256: r.fixture.snapshotSHA256, CSVSHA256: r.fixture.csvSHA256, ChunkBytes: chunk, ChunkCount: count, LastChunkBytes: last, RenderCallsPerOp: r.renderCalls, ChunksPerOp: count, FullProcessedBytesPerOp: r.processed, CacheHits: after.hits - before.hits, CacheMisses: after.misses - before.misses, ResidentBytes: after.residentBytes, InflightBytes: after.inflightBytes, ActualRenderCalls: after.renderCalls - before.renderCalls}
				data, err := json.Marshal(m)
				if err != nil || len(data) > 2048 {
					t.Fatal("bounded cache measurement output failed")
				}
				t.Logf("MEASUREMENT176 %s", data)
			}
		}
	}
}
func BenchmarkOptimization176CSV(b *testing.B) {
	for _, size := range []int{1 << 20, 8 << 20, 16 << 20} {
		b.Run(fmt.Sprintf("%dMiB", size>>20), func(b *testing.B) {
			for _, mode := range []string{"Cold", "Warm"} {
				b.Run(mode, func(b *testing.B) {
					for _, operation := range []string{"Full", "Chunk64KiB", "Chunk512KiB"} {
						b.Run(operation, func(b *testing.B) {
							b.StopTimer()
							// Exact 1x is the recorded comparison contract. This also prevents a
							// cold mode from silently becoming warm on later adaptive iterations.
							if b.N != 1 {
								b.Fatal("use -benchtime=1x for exact whole-download comparison")
							}
							r := optimization176CSVPrepare(b, size)
							if mode == "Warm" {
								r.warm(b)
							}
							op := "full"
							if operation == "Chunk64KiB" {
								op = "chunk64"
							}
							if operation == "Chunk512KiB" {
								op = "chunk512"
							}
							b.ReportAllocs()
							b.ResetTimer()
							b.StartTimer()
							r.download(b, op)
							b.StopTimer()
							chunks := 0
							if op != "full" {
								step := 64 << 10
								if op == "chunk512" {
									step = 512 << 10
								}
								chunks = (size + step - 1) / step
							}
							b.ReportMetric(float64(r.renderCalls), "rendercalls/op")
							b.ReportMetric(float64(chunks), "chunks/op")
							b.ReportMetric(float64(r.processed), "fullprocessedbytes/op")
						})
					}
				})
			}
		})
	}
}
