package project

import (
	"path"
	"strings"
	"unicode/utf8"

	"copypaste.hk/platform/internal/core"
)

const TemplateFileMaxBytes = 48 * 1024
const TemplateFileMaxItems = 20

// Template files are literal, administrator-reviewed neutral documents. No
// interpolation, model invocation, external source or executable recipe exists.
type TemplateFile struct {
	Key       string `json:"key"`
	Folder    string `json:"folder"`
	Name      string `json:"name"`
	MediaType string `json:"media_type"`
	Content   string `json:"content"`
}

func validTemplateFiles(in []TemplateFile, folders []string) ([]TemplateFile, error) {
	if len(in) == 0 {
		return nil, nil
	} // omission preserves all legacy hashes/snapshots
	if len(in) > TemplateFileMaxItems {
		return nil, core.Invalid("schema.files", "模板文件最多20项")
	}
	allowed := map[string]bool{"": true, "合同": true, "交付": true, "工作资料": true}
	for _, name := range folders {
		key, err := core.StorageNameKey(name)
		if err != nil {
			return nil, err
		}
		allowed[key] = true
	}
	keys, targets := map[string]bool{}, map[string]bool{}
	for _, f := range in {
		if !templateKey.MatchString(f.Key) || keys[f.Key] {
			return nil, core.Invalid("schema.files.key", "模板文件标识需唯一且为1至64位小写字母、数字或连字符")
		}
		keys[f.Key] = true
		folderKey := ""
		if f.Folder != "" {
			var err error
			folderKey, err = core.StorageNameKey(f.Folder)
			if err != nil {
				return nil, err
			}
		}
		if !allowed[folderKey] {
			return nil, core.Invalid("schema.files.folder", "模板文件仅可放在根目录、标准目录或本模板声明的一级目录")
		}
		nameKey, err := core.StorageNameKey(f.Name)
		if err != nil {
			return nil, err
		}
		target := folderKey + "/" + nameKey
		if targets[target] {
			return nil, core.Invalid("schema.files.name", "同一目标目录的模板文件名称不能重复")
		}
		targets[target] = true
		// A file in the root cannot collide with a standard/template directory.
		if folderKey == "" && allowed[nameKey] {
			return nil, core.Invalid("schema.files.name", "模板文件不能与根目录下的逻辑目录重名")
		}
		ext := strings.ToLower(path.Ext(f.Name))
		if !((f.MediaType == "text/plain" && ext == ".txt") || (f.MediaType == "text/markdown" && (ext == ".md" || ext == ".markdown"))) {
			return nil, core.Invalid("schema.files.media_type", "模板文件仅支持扩展名一致的TXT或Markdown")
		}
		withoutCRLF := strings.ReplaceAll(f.Content, "\r\n", "")
		if len(f.Content) < 1 || len(f.Content) > TemplateFileMaxBytes || !utf8.ValidString(f.Content) || strings.ContainsRune(f.Content, 0) || strings.ContainsRune(withoutCRLF, '\r') || (strings.Contains(f.Content, "\r\n") && strings.ContainsRune(withoutCRLF, '\n')) {
			return nil, core.Invalid("schema.files.content", "模板正文需为1字节至48KiB的UTF-8文字，不能含NUL、裸CR或混合换行")
		}
	}
	return in, nil
}
