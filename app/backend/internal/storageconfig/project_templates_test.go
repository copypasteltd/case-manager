package storageconfig

import "testing"

func TestProjectTemplateWriterSeparateCredentials(t *testing.T) {
	t.Setenv("CP_PROJECT_TEMPLATE_DRAFT_DRIVER", "disabled")
	writer, err := LoadProjectTemplateWriter()
	if err != nil || writer != nil {
		t.Fatal("disabled template writer must not acquire credentials")
	}
	t.Setenv("CP_PROJECT_TEMPLATE_DRAFT_DRIVER", "local")
	if _, err = LoadProjectTemplateWriter(); err == nil {
		t.Fatal("unknown provider accepted")
	}
	t.Setenv("CP_PROJECT_TEMPLATE_DRAFT_DRIVER", "oss")
	t.Setenv("CP_STORAGE_DRIVER", "r2")
	if _, err = LoadProjectTemplateWriter(); err == nil {
		t.Fatal("provider drift accepted")
	}
	t.Setenv("CP_STORAGE_DRIVER", "oss")
	t.Setenv("CP_OSS_AGENT_DRAFT_WRITER_ACCESS_KEY_ID", "not-a-template-key")
	t.Setenv("CP_OSS_AGENT_DRAFT_WRITER_ACCESS_KEY_SECRET", "not-a-template-secret")
	t.Setenv("CP_OSS_PROJECT_TEMPLATE_DRAFT_WRITER_ACCESS_KEY_ID", "")
	t.Setenv("CP_OSS_PROJECT_TEMPLATE_DRAFT_WRITER_ACCESS_KEY_SECRET", "")
	if _, err = LoadProjectTemplateWriter(); err == nil {
		t.Fatal("agent credentials must not enable project template uploads")
	}
}
