package storageconfig

import (
	"errors"
	"os"

	"copypaste.hk/platform/internal/objectstore"
)

// LoadProjectTemplateWriter uses a dedicated draft-part identity. It never
// borrows the agent writer or the upload lifecycle/promote identity. A disabled
// writer is explicit: project initialization remains pending, not falsely complete.
func LoadProjectTemplateWriter() (objectstore.Store, error) {
	provider := os.Getenv("CP_PROJECT_TEMPLATE_DRAFT_DRIVER")
	if provider == "" || provider == "disabled" {
		return nil, nil
	}
	if provider != "oss" && provider != "r2" {
		return nil, errors.New("CP_PROJECT_TEMPLATE_DRAFT_DRIVER must be disabled, oss or r2")
	}
	active, err := driver()
	if err != nil {
		return nil, err
	}
	if active != provider {
		return nil, errors.New("project template draft writer must match the active upload provider")
	}
	writer, _, err := roleStore(provider, "PROJECT_TEMPLATE_DRAFT_WRITER")
	if err != nil {
		return nil, err
	}
	return writer, nil
}
