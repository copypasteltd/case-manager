package project

import (
	"context"
	"encoding/json"
	"strings"
	"testing"

	"copypaste.hk/platform/internal/core"
)

func TestApprovedPlanInitializationCommandBoundary(t *testing.T) {
	planID, runID := core.NewID(), core.NewID()
	input := Create{Name: "Fixed project", Type: "general", OwnerID: core.NewID(), Classification: "internal"}
	body, _ := json.Marshal(input)
	command := core.Command{Actor: core.Actor{RunID: runID}, Route: "/internal/agent-plans/project.create", Key: "agent-plan:" + planID, Body: body}
	hash := strings.Repeat("a", 64)
	if _, err := approvedPlanPayload(command, input, planID, hash); err != nil {
		t.Fatal("exact internal command rejected", err)
	}
	for _, test := range []struct {
		name   string
		change func(*core.Command)
	}{
		{"human cannot select delegation", func(c *core.Command) { c.Actor.RunID = "" }},
		{"public route cannot select delegation", func(c *core.Command) { c.Route = "/v1/projects" }},
		{"other plan key cannot select delegation", func(c *core.Command) { c.Key = "agent-plan:" + core.NewID() }},
		{"different payload cannot select delegation", func(c *core.Command) { c.Body = []byte("{}") }},
	} {
		t.Run(test.name, func(t *testing.T) {
			changed := command
			test.change(&changed)
			if _, err := approvedPlanPayload(changed, input, planID, hash); core.PublicError(err).Code != "FORBIDDEN" {
				t.Fatal("forged source accepted", err)
			}
		})
	}
	service := &Service{}
	if _, err := service.CreateFromApprovedPlan(context.Background(), command, input, planID, hash); core.PublicError(err).Code != "FORBIDDEN" {
		t.Fatal("approved-plan entry opened its own transaction", err)
	}
}

func TestOrdinaryTemplateInitializationCannotBorrowExecutionSession(t *testing.T) {
	a := core.Actor{OrgID: core.NewID(), UserID: core.NewID(), RunID: core.NewID(), SessionID: core.NewID(), Channel: "android"}
	service := &Service{}
	template := Template{Schema: TemplateSchema{Files: []TemplateFile{{Key: "scope", Name: "scope.md", MediaType: "text/markdown", Content: "fixed"}}}}
	if err := service.initializeTemplateFiles(context.Background(), nil, a, "", "", "internal", template, nil); core.PublicError(err).Code != "FORBIDDEN" {
		t.Fatal("public execution Actor forged an interactive source", err)
	}
	template.Schema.Files = nil
	if err := service.initializeTemplateFiles(context.Background(), nil, a, "", "", "internal", template, nil); err != nil {
		t.Fatal("legacy no-files execution acquired a new session requirement", err)
	}
}
