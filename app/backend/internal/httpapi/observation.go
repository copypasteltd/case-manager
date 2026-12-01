package httpapi

import (
	"bufio"
	"context"
	"io"
	"net"
	"net/http"
	"os"
	"regexp"
	"time"

	"copypaste.hk/platform/internal/core"
	"copypaste.hk/platform/internal/platform"
)

type requestObservationKey struct{}
type requestObservation struct{ errorCode string }

var observationCode = regexp.MustCompile(`^[A-Z][A-Z0-9_]{1,79}$`)
var observationRelease = regexp.MustCompile(`^r-[a-f0-9]{24}$`)
var observationConfiguration = regexp.MustCompile(`^[a-z][a-z0-9-]{2,63}$`)

func observationIdentity(name string, allowed *regexp.Regexp) string {
	value := os.Getenv(name)
	if !allowed.MatchString(value) {
		return "unknown"
	}
	return value
}

func recordRequestError(r *http.Request, code string) {
	if o, ok := r.Context().Value(requestObservationKey{}).(*requestObservation); ok {
		if observationCode.MatchString(code) {
			o.errorCode = code
		} else {
			o.errorCode = "INTERNAL_ERROR"
		}
	}
}

func observationMethod(method string) string {
	switch method {
	case "GET", "HEAD", "POST", "PATCH", "PUT", "DELETE", "OPTIONS", "CONNECT", "TRACE":
		return method
	default:
		return "OTHER"
	}
}

// observeHTTP never records raw paths/queries/headers, bodies, actors, tenants or
// resource IDs. Pattern is set by ServeMux from registered route templates.
// Request IDs are generated here, never accepted from an untrusted header.
func (s *Server) observeHTTP(next http.Handler) http.Handler {
	release := observationIdentity("CP_RELEASE_ID", observationRelease)
	configuration := observationIdentity("CP_CONFIGURATION_ID", observationConfiguration)
	databaseEnabled := platform.ReadDatabaseObservation(s.DB).Enabled
	return http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		started := time.Now()
		observation := &requestObservation{}
		ctx := context.WithValue(r.Context(), requestKey{}, core.NewID())
		ctx = context.WithValue(ctx, requestObservationKey{}, observation)
		var database *platform.RequestDatabaseObservation
		if databaseEnabled {
			ctx, database = platform.ObserveRequestDatabase(ctx)
		}
		r = r.WithContext(ctx)
		w, response := observeResponseWriter(w)
		w.Header().Set("X-Request-ID", requestID(r))
		w.Header().Set("X-Content-Type-Options", "nosniff")
		w.Header().Set("Referrer-Policy", "no-referrer")
		w.Header().Set("Cache-Control", "no-store")
		defer func() {
			if recover() != nil {
				s.Logger.Error("request panic", "request_id", requestID(r))
				recordRequestError(r, "INTERNAL_ERROR")
				if !response.committed {
					s.fail(w, r, core.Fail(500, "INTERNAL_ERROR", "请求未能完成"))
				}
			}
			route := r.Pattern
			if route == "" {
				route = "<unmatched>"
			}
			if !response.committed && r.Context().Err() != nil && observation.errorCode == "" {
				observation.errorCode = "REQUEST_CANCELED"
			}
			fields := []any{"request_id", requestID(r), "method", observationMethod(r.Method), "route", route,
				"status", response.status, "error_code", observation.errorCode,
				"duration_ms", time.Since(started).Milliseconds(), "response_committed", response.committed,
				"release", release, "configuration", configuration, "database_observation_enabled", databaseEnabled}
			if database != nil {
				// Fixed-size sampled client durations only; never SQL/args/connection.
				fields = append(fields, "database_client_sample", database.Snapshot())
			}
			s.Logger.Info("request", fields...)
		}()
		next.ServeHTTP(w, r)
	})
}

// The wrapper retains streaming/download semantics and exposes Unwrap for
// ResponseController deadlines/full duplex. Optional Flush/Hijack/Push are
// advertised if and only if the underlying writer implements them.
type observedResponseWriter struct {
	http.ResponseWriter
	status    int
	committed bool
}

func (w *observedResponseWriter) Unwrap() http.ResponseWriter { return w.ResponseWriter }
func (w *observedResponseWriter) WriteHeader(status int) {
	if w.committed {
		return
	}
	w.ResponseWriter.WriteHeader(status)
	if status >= 200 || status == http.StatusSwitchingProtocols {
		w.status, w.committed = status, true
	}
}
func (w *observedResponseWriter) Write(body []byte) (int, error) {
	if !w.committed {
		w.WriteHeader(http.StatusOK)
	}
	return w.ResponseWriter.Write(body)
}
func (w *observedResponseWriter) ReadFrom(reader io.Reader) (int64, error) {
	if !w.committed {
		w.WriteHeader(http.StatusOK)
	}
	if rf, ok := w.ResponseWriter.(io.ReaderFrom); ok {
		return rf.ReadFrom(reader)
	}
	// Hide our ReadFrom on this fallback to avoid io.Copy recursion.
	return io.Copy(struct{ io.Writer }{w}, reader)
}

type observedFlush struct{ writer *observedResponseWriter }

func (f observedFlush) FlushError() error {
	if !f.writer.committed {
		f.writer.WriteHeader(http.StatusOK)
	}
	return http.NewResponseController(f.writer.ResponseWriter).Flush()
}
func (f observedFlush) Flush() { _ = f.FlushError() }

type observedHijack struct{ writer *observedResponseWriter }

func (h observedHijack) Hijack() (net.Conn, *bufio.ReadWriter, error) {
	conn, buffer, err := h.writer.ResponseWriter.(http.Hijacker).Hijack()
	if err == nil && !h.writer.committed {
		// The upgraded protocol owns its response bytes; status is unknown here.
		h.writer.status, h.writer.committed = 0, true
	}
	return conn, buffer, err
}

type observedPush struct{ writer *observedResponseWriter }

func (p observedPush) Push(target string, options *http.PushOptions) error {
	return p.writer.ResponseWriter.(http.Pusher).Push(target, options)
}

func observeResponseWriter(writer http.ResponseWriter) (http.ResponseWriter, *observedResponseWriter) {
	w := &observedResponseWriter{ResponseWriter: writer, status: http.StatusOK}
	mask := 0
	if _, ok := writer.(http.Flusher); ok {
		mask |= 1
	}
	if _, ok := writer.(http.Hijacker); ok {
		mask |= 2
	}
	if _, ok := writer.(http.Pusher); ok {
		mask |= 4
	}
	switch mask {
	case 1:
		return struct {
			*observedResponseWriter
			observedFlush
		}{w, observedFlush{w}}, w
	case 2:
		return struct {
			*observedResponseWriter
			observedHijack
		}{w, observedHijack{w}}, w
	case 3:
		return struct {
			*observedResponseWriter
			observedFlush
			observedHijack
		}{w, observedFlush{w}, observedHijack{w}}, w
	case 4:
		return struct {
			*observedResponseWriter
			observedPush
		}{w, observedPush{w}}, w
	case 5:
		return struct {
			*observedResponseWriter
			observedFlush
			observedPush
		}{w, observedFlush{w}, observedPush{w}}, w
	case 6:
		return struct {
			*observedResponseWriter
			observedHijack
			observedPush
		}{w, observedHijack{w}, observedPush{w}}, w
	case 7:
		return struct {
			*observedResponseWriter
			observedFlush
			observedHijack
			observedPush
		}{w, observedFlush{w}, observedHijack{w}, observedPush{w}}, w
	default:
		return w, w
	}
}
