package project

import (
	"encoding/json"
	"strings"
	"testing"

	"copypaste.hk/platform/internal/core"
	"copypaste.hk/platform/internal/jobqueue"
)

func TestTemplateFilesLegacyDigestAndBounds(t *testing.T) {
	legacy := Template{Key: "legacy", Name: "Legacy", Description: "", Schema: TemplateSchema{Folders: []string{}, Tasks: []TemplateTask{}, Milestones: []TemplateMilestone{}}}
	exact := []byte(`{"key":"legacy","name":"Legacy","description":"","schema":{"folders":[],"tasks":[],"milestones":[]}}`)
	canonical, _ := core.CanonicalJSON(exact)
	if templateDigest(legacy) != core.Digest(canonical) {
		t.Fatal("legacy template hash changed")
	}
	legacy.Schema.Files = []TemplateFile{}
	if templateDigest(legacy) != core.Digest(canonical) {
		t.Fatal("empty optional files altered historical hash")
	}
	good := TemplateFile{Key: "scope", Folder: "工作资料", Name: "scope.md", MediaType: "text/markdown", Content: "# 核对范围\nBy a human.\n"}
	for _, text := range []string{"a", "a\n", "a\r\n", strings.Repeat("x", TemplateFileMaxBytes)} {
		v := good
		v.Content = text
		if _, err := validTemplateFiles([]TemplateFile{v}, nil); err != nil {
			t.Fatal(err)
		}
	}
	cases := map[string]func(*TemplateFile){
		"empty": func(v *TemplateFile) { v.Content = "" }, "oversize": func(v *TemplateFile) { v.Content = strings.Repeat("x", TemplateFileMaxBytes+1) },
		"nul": func(v *TemplateFile) { v.Content = "a\x00b" }, "invalid utf8": func(v *TemplateFile) { v.Content = string([]byte{0xff}) },
		"bare cr": func(v *TemplateFile) { v.Content = "a\rb" }, "mixed": func(v *TemplateFile) { v.Content = "a\r\nb\n" },
		"unknown folder": func(v *TemplateFile) { v.Folder = "Missing" }, "path name": func(v *TemplateFile) { v.Name = "../scope.md" },
		"wrong format": func(v *TemplateFile) { v.MediaType = "text/html" }, "wrong extension": func(v *TemplateFile) { v.Name = "run.sh" },
		"key": func(v *TemplateFile) { v.Key = "../bad" },
	}
	for name, change := range cases {
		t.Run(name, func(t *testing.T) {
			v := good
			change(&v)
			if _, err := validTemplateFiles([]TemplateFile{v}, nil); err == nil {
				t.Fatal("invalid literal admitted")
			}
		})
	}
	if _, err := validTemplateFiles([]TemplateFile{good, good}, nil); err == nil {
		t.Fatal("duplicate key admitted")
	}
	other := good
	other.Key = "other"
	other.Name = "SCOPE.MD"
	if _, err := validTemplateFiles([]TemplateFile{good, other}, nil); err == nil {
		t.Fatal("normalized target collision admitted")
	}
	many := make([]TemplateFile, 21)
	if _, err := validTemplateFiles(many, nil); err == nil {
		t.Fatal("unbounded files admitted")
	}
	schema := legacy.Schema
	for i := 0; i < 6; i++ {
		v := good
		v.Key = string(rune('a' + i))
		v.Name = v.Key + ".md"
		v.Content = strings.Repeat("x", TemplateFileMaxBytes)
		schema.Files = append(schema.Files, v)
	}
	if _, err := validTemplateSchema(schema); err == nil {
		t.Fatal("whole schema byte bound ignored")
	}
	v, err := validTemplateSchema(legacy.Schema)
	if err != nil || v.Files != nil {
		t.Fatal("empty files did not normalize to omission", err)
	}
}
func TestTemplateFileJobFixedInput(t *testing.T) {
	id := core.NewID()
	body, _ := json.Marshal(templateFileJob{AttemptID: id, Step: 1})
	j := jobqueue.Job{Kind: TemplateFileJobKinds[0], Lane: TemplateFileLane, PayloadVersion: 1, Payload: body}
	if _, err := decodeTemplateFileJob(j); err != nil {
		t.Fatal(err)
	}
	for _, raw := range []string{`{"attempt_id":"bad","step":1}`, `{"attempt_id":"` + id + `","step":0}`, `{"attempt_id":"` + id + `","step":1,"content":"injected"}`, string(body) + " {}"} {
		x := j
		x.Payload = []byte(raw)
		if _, err := decodeTemplateFileJob(x); err == nil {
			t.Fatal("invalid fixed job accepted", raw)
		}
	}
	for _, code := range []string{"AUTHORIZATION_CHANGED", "TEMPLATE_ATTEMPT_EXPIRED", "FORBIDDEN", "NOT_FOUND"} {
		if !needsTemplateAuthorization(code) {
			t.Fatal("authorization stop lost", code)
		}
	}
}
