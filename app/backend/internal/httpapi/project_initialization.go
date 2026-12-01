package httpapi

import (
	"context"
	"copypaste.hk/platform/internal/core"
	"copypaste.hk/platform/internal/project"
	"net/http"
)

func (s *Server) projectInitializationRoutes(mux *http.ServeMux) {
	mux.HandleFunc("GET /v1/projects/{id}/initialization", read(s, "ProjectInitializationResponse", func(ctx context.Context, a core.Actor, r *http.Request) (any, error) {
		if r.URL.RawQuery != "" {
			return nil, core.Invalid("query", "初始化状态不接受额外筛选")
		}
		return s.Projects.Initialization(ctx, a, r.PathValue("id"))
	}))
	mux.HandleFunc("POST /v1/projects/{id}/initialization/retry", command(s, "ProjectInitializationRetry", "ProjectInitializationResponse", func(ctx context.Context, c core.Command, r *http.Request, in project.InitializationRetry) (core.Result, error) {
		return s.Projects.RetryInitialization(ctx, c, r.PathValue("id"), in)
	}))
	mux.HandleFunc("GET /v1/projects/{id}/initialization/history", read(s, "ProjectInitializationEventListResponse", func(ctx context.Context, a core.Actor, r *http.Request) (any, error) {
		for k := range r.URL.Query() {
			if k != "cursor" && k != "limit" {
				return nil, core.Invalid("query", "初始化历史仅接受分页参数")
			}
		}
		f, err := filter(r)
		if err != nil {
			return nil, err
		}
		return s.Projects.InitializationHistory(ctx, a, r.PathValue("id"), f)
	}))
}
