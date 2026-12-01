package platform

import (
	"encoding/base64"
	"strings"
	"testing"
)

func TestExplicitIntranetHTTPProfile(t *testing.T) {
	t.Setenv("CP_ENV", "intranet")
	t.Setenv("CP_HTTP_ADDR", "127.0.0.1:18440")
	t.Setenv("CP_DATABASE_URL", "postgresql://synthetic:synthetic@127.0.0.1:18432/copypaste?sslmode=disable")
	t.Setenv("CP_MIGRATION_DATABASE_URL", "")
	t.Setenv("CP_PUBLIC_ORIGIN", "http://192.168.196.204:18480")
	t.Setenv("CP_CURSOR_KEY", strings.Repeat("synthetic-cursor", 3))
	t.Setenv("CP_MFA_KEY", base64.StdEncoding.EncodeToString([]byte("01234567890123456789012345678901")))
	for _, key := range []string{"CP_WECHAT_APP_ID", "CP_WECHAT_APP_SECRET", "CP_DOUYIN_APP_ID", "CP_DOUYIN_APP_SECRET", "CP_MINIAPP_IDENTITY_KEY"} {
		t.Setenv(key, "")
	}
	cfg, err := LoadConfig()
	if err != nil || cfg.SecureCookies || cfg.Environment != "intranet" {
		t.Fatal("explicit intranet HTTP config", err)
	}
	if _, err = LoadWorkerConfig(); err != nil {
		t.Fatal("intranet loopback worker config", err)
	}
	// User-selected intranet HTTP must not silently become the production default.
	t.Setenv("CP_ENV", "production")
	if _, err = LoadConfig(); err == nil {
		t.Fatal("production HTTP unexpectedly accepted")
	}
	if _, err = LoadWorkerConfig(); err == nil {
		t.Fatal("production non-TLS database unexpectedly accepted")
	}
}
