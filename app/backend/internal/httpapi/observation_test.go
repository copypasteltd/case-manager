package httpapi

import (
	"bufio"
	"bytes"
	"context"
	"encoding/json"
	"io"
	"log/slog"
	"net"
	"net/http"
	"net/http/httptest"
	"strings"
	"testing"
	"time"

	"copypaste.hk/platform/internal/core"
	"copypaste.hk/platform/internal/platform"
	"copypaste.hk/platform/internal/project"
)

func lastObservation(t *testing.T, logs *bytes.Buffer) map[string]any {
	t.Helper()
	decoder := json.NewDecoder(strings.NewReader(logs.String()))
	var last map[string]any
	for decoder.More() {
		var record map[string]any
		if err := decoder.Decode(&record); err != nil {
			t.Fatal("invalid structured observation", err)
		}
		if record["msg"] == "request" {
			last = record
		}
	}
	if last == nil {
		t.Fatal("request observation missing")
	}
	return last
}

func TestHTTPObservationTemplateStatusAndRedaction(t *testing.T) {
	var logs bytes.Buffer
	s := &Server{Logger: slog.New(slog.NewJSONHandler(&logs, nil))}
	mux := http.NewServeMux()
	mux.HandleFunc("GET /v1/files/{id}", func(w http.ResponseWriter, r *http.Request) {
		s.fail(w, r, core.Missing())
	})
	request := httptest.NewRequest("GET", "/v1/files/synthetic-resource-secret?token=synthetic-query-secret", strings.NewReader("synthetic-body-secret"))
	request.Header.Set("Authorization", "Bearer synthetic-auth-secret")
	request.Header.Set("X-Request-ID", "synthetic-header-secret")
	response := httptest.NewRecorder()
	s.observeHTTP(mux).ServeHTTP(response, request)
	record := lastObservation(t, &logs)
	if response.Code != 404 || record["status"] != float64(404) || record["route"] != "GET /v1/files/{id}" || record["error_code"] != "RESOURCE_NOT_FOUND" || record["response_committed"] != true || record["request_id"] != response.Header().Get("X-Request-ID") {
		t.Fatal("template/status/error correlation changed", record)
	}
	for _, forbidden := range []string{"synthetic-resource-secret", "synthetic-query-secret", "synthetic-body-secret", "synthetic-auth-secret", "synthetic-header-secret", `"path":`} {
		if strings.Contains(logs.String(), forbidden) {
			t.Fatal("sensitive/high-cardinality request material logged", forbidden)
		}
	}
}

func TestHTTPObservationUnmatchedCORSAndPreflight(t *testing.T) {
	for _, tc := range []struct {
		method, target, origin, route, code string
		status                              int
	}{
		{"GET", "/synthetic-resource-secret", "", "/", "RESOURCE_NOT_FOUND", 404},
		{"GET", "/synthetic-resource-secret", "https://denied.invalid", "<unmatched>", "FORBIDDEN", 403},
		{"OPTIONS", "/synthetic-resource-secret", "https://allowed.invalid", "<unmatched>", "", 204},
		{"GET", "/health/live", "", "GET /health/live", "", 200},
	} {
		var logs bytes.Buffer
		s := &Server{Projects: &project.Service{}, Logger: slog.New(slog.NewJSONHandler(&logs, nil)), Config: platform.Config{AllowedOrigins: map[string]bool{"https://allowed.invalid": true}}}
		request := httptest.NewRequest(tc.method, tc.target, nil)
		if tc.origin != "" {
			request.Header.Set("Origin", tc.origin)
		}
		response := httptest.NewRecorder()
		s.Handler().ServeHTTP(response, request)
		record := lastObservation(t, &logs)
		if response.Code != tc.status || record["status"] != float64(tc.status) || record["route"] != tc.route || record["error_code"] != tc.code || strings.Contains(logs.String(), "synthetic-resource-secret") {
			t.Fatal("unmatched/preflight leaked path or wrong status", tc, record)
		}
	}
}

func TestHTTPObservationPanicCancelAndStreamCommit(t *testing.T) {
	for _, tc := range []struct{ stream, cancel bool }{{}, {stream: true}, {cancel: true}} {
		var logs bytes.Buffer
		s := &Server{Logger: slog.New(slog.NewJSONHandler(&logs, nil))}
		handler := s.observeHTTP(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
			if tc.cancel {
				s.fail(w, r, context.Canceled)
				return
			}
			if tc.stream {
				w.WriteHeader(206)
				_, _ = io.WriteString(w, "synthetic-stream")
				w.(http.Flusher).Flush()
			}
			panic("synthetic-panic-secret")
		}))
		request := httptest.NewRequest("GET", "/unmatched-secret", nil)
		if tc.cancel {
			ctx, cancel := context.WithCancel(request.Context())
			cancel()
			request = request.WithContext(ctx)
		}
		response := httptest.NewRecorder()
		handler.ServeHTTP(response, request)
		record := lastObservation(t, &logs)
		want, code := 500, "INTERNAL_ERROR"
		if tc.stream {
			want = 206
		}
		if tc.cancel {
			want, code = 200, "REQUEST_CANCELED"
		}
		if record["status"] != float64(want) || record["error_code"] != code || strings.Contains(logs.String(), "synthetic-panic-secret") || strings.Contains(logs.String(), "unmatched-secret") {
			t.Fatal("panic/cancel/committed response observation changed", tc, record)
		}
		if tc.stream && response.Body.String() != "synthetic-stream" {
			t.Fatal("panic appended an error into committed stream")
		}
		if tc.cancel && (response.Body.Len() != 0 || record["response_committed"] != false) {
			t.Fatal("cancellation wrote a new response")
		}
	}
}

type observationWriter struct {
	header                             http.Header
	body                               bytes.Buffer
	status                             int
	readFrom, flushes, pushes, hijacks int
	deadline                           time.Time
}

func (w *observationWriter) Header() http.Header {
	if w.header == nil {
		w.header = http.Header{}
	}
	return w.header
}
func (w *observationWriter) WriteHeader(status int) {
	if status >= 200 && w.status == 0 {
		w.status = status
	}
}
func (w *observationWriter) Write(body []byte) (int, error) {
	if w.status == 0 {
		w.status = 200
	}
	return w.body.Write(body)
}
func (w *observationWriter) ReadFrom(r io.Reader) (int64, error) {
	w.readFrom++
	return w.body.ReadFrom(r)
}
func (w *observationWriter) SetWriteDeadline(d time.Time) error { w.deadline = d; return nil }

type observationTestFlush struct{ writer *observationWriter }

func (f observationTestFlush) Flush() { f.writer.flushes++ }

type observationTestHijack struct{ writer *observationWriter }

func (h observationTestHijack) Hijack() (net.Conn, *bufio.ReadWriter, error) {
	h.writer.hijacks++
	return nil, nil, nil
}

type observationTestPush struct{ writer *observationWriter }

func (p observationTestPush) Push(string, *http.PushOptions) error { p.writer.pushes++; return nil }

func writerWithObservationCapabilities(w *observationWriter, mask int) http.ResponseWriter {
	switch mask {
	case 1:
		return struct {
			*observationWriter
			observationTestFlush
		}{w, observationTestFlush{w}}
	case 2:
		return struct {
			*observationWriter
			observationTestHijack
		}{w, observationTestHijack{w}}
	case 3:
		return struct {
			*observationWriter
			observationTestFlush
			observationTestHijack
		}{w, observationTestFlush{w}, observationTestHijack{w}}
	case 4:
		return struct {
			*observationWriter
			observationTestPush
		}{w, observationTestPush{w}}
	case 5:
		return struct {
			*observationWriter
			observationTestFlush
			observationTestPush
		}{w, observationTestFlush{w}, observationTestPush{w}}
	case 6:
		return struct {
			*observationWriter
			observationTestHijack
			observationTestPush
		}{w, observationTestHijack{w}, observationTestPush{w}}
	case 7:
		return struct {
			*observationWriter
			observationTestFlush
			observationTestHijack
			observationTestPush
		}{w, observationTestFlush{w}, observationTestHijack{w}, observationTestPush{w}}
	default:
		return w
	}
}

type observationOnlyReader struct{ io.Reader }

func TestHTTPObservationWriterPreservesControllerAndDownloadCapabilities(t *testing.T) {
	for mask := 0; mask < 8; mask++ {
		underlying := &observationWriter{}
		original := writerWithObservationCapabilities(underlying, mask)
		writer, observed := observeResponseWriter(original)
		_, flush := writer.(http.Flusher)
		_, hijack := writer.(http.Hijacker)
		_, push := writer.(http.Pusher)
		if flush != (mask&1 != 0) || hijack != (mask&2 != 0) || push != (mask&4 != 0) || writer.(interface{ Unwrap() http.ResponseWriter }).Unwrap() != original {
			t.Fatal("optional capabilities or unwrap changed", mask)
		}
		deadline := time.Now().Add(time.Second)
		if err := http.NewResponseController(writer).SetWriteDeadline(deadline); err != nil || underlying.deadline != deadline {
			t.Fatal("controller did not unwrap", mask, err)
		}
		writer.WriteHeader(103)
		writer.WriteHeader(206)
		writer.WriteHeader(500)
		if n, err := io.Copy(writer, observationOnlyReader{strings.NewReader("download-bytes")}); err != nil || n != 14 || underlying.readFrom != 1 || observed.status != 206 || underlying.body.String() != "download-bytes" {
			t.Fatal("ReaderFrom or first-final-status changed", mask, err)
		}
		if flush {
			writer.(http.Flusher).Flush()
			if underlying.flushes != 1 {
				t.Fatal("SSE flush lost")
			}
		}
		if push {
			if err := writer.(http.Pusher).Push("/asset", nil); err != nil || underlying.pushes != 1 {
				t.Fatal("push forwarding changed")
			}
		}
		if hijack {
			if _, _, err := http.NewResponseController(writer).Hijack(); err != nil || underlying.hijacks != 1 {
				t.Fatal("hijack forwarding changed")
			}
		}
	}
}

func TestHTTPObservationIdentityRejectsUnboundedEnvironment(t *testing.T) {
	t.Setenv("CP_RELEASE_ID", "synthetic-secret-release")
	t.Setenv("CP_CONFIGURATION_ID", "postgres://synthetic-secret")
	if observationIdentity("CP_RELEASE_ID", observationRelease) != "unknown" || observationIdentity("CP_CONFIGURATION_ID", observationConfiguration) != "unknown" {
		t.Fatal("untrusted environment labels echoed")
	}
	t.Setenv("CP_RELEASE_ID", "r-0123456789abcdef01234567")
	t.Setenv("CP_CONFIGURATION_ID", "local-server-169")
	if observationIdentity("CP_RELEASE_ID", observationRelease) == "unknown" || observationIdentity("CP_CONFIGURATION_ID", observationConfiguration) == "unknown" {
		t.Fatal("bounded identities rejected")
	}
}
