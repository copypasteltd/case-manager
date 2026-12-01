package platform

import (
	"strings"
	"testing"
	"time"
)

func settingsEnvironment(values map[string]string) func(string) string {
	return func(key string) string { return values[key] }
}

func TestDatabasePoolSettingsDefaultAndExplicitBounds(t *testing.T) {
	s, err := databasePoolSettings(settingsEnvironment(nil))
	if err != nil || s != defaultDatabasePoolSettings() || s.MaxConns != 10 || s.MinConns != 1 || s.StatementTimeout != 15*time.Second || s.IdleTransactionTimeout != 15*time.Second || s.MaxConnLifetime != 30*time.Minute {
		t.Fatal("database defaults changed", s, err)
	}
	s, err = databasePoolSettings(settingsEnvironment(map[string]string{
		"CP_DB_POOL_MAX_CONNS": "3", "CP_DB_POOL_MIN_CONNS": "0", "CP_DB_POOL_MAX_CONN_LIFETIME": "1m",
		"CP_DB_STATEMENT_TIMEOUT": "2s", "CP_DB_IDLE_TRANSACTION_TIMEOUT": "1500ms",
	}))
	if err != nil || s.MaxConns != 3 || s.MinConns != 0 || s.MaxConnLifetime != time.Minute || s.StatementTimeout != 2*time.Second || s.IdleTransactionTimeout != 1500*time.Millisecond {
		t.Fatal("explicit bounded settings not applied", s, err)
	}
	for _, values := range []map[string]string{
		{"CP_DB_POOL_MAX_CONNS": "0"}, {"CP_DB_POOL_MAX_CONNS": "65"},
		{"CP_DB_POOL_MIN_CONNS": "-1"}, {"CP_DB_POOL_MIN_CONNS": "11"},
		{"CP_DB_POOL_MAX_CONNS": "18446744073709551616"},
		{"CP_DB_POOL_MAX_CONN_LIFETIME": "59s"}, {"CP_DB_POOL_MAX_CONN_LIFETIME": "24h1s"},
		{"CP_DB_STATEMENT_TIMEOUT": "0"}, {"CP_DB_STATEMENT_TIMEOUT": "60.001s"},
		{"CP_DB_STATEMENT_TIMEOUT": "1000000001ns"}, {"CP_DB_IDLE_TRANSACTION_TIMEOUT": "-1s"},
		{"CP_DB_POOL_MAX_CONNS": "synthetic-secret-parameter"},
	} {
		_, err = databasePoolSettings(settingsEnvironment(values))
		if err == nil || strings.Contains(err.Error(), "synthetic-secret-parameter") {
			t.Fatal("invalid input accepted or value disclosed", values)
		}
	}
}

func TestDatabaseBudgetReportsExactParametersWithoutTuning(t *testing.T) {
	baseline := defaultDatabasePoolSettings()
	pools := []DatabasePoolSettings{baseline, baseline, baseline, baseline}
	r, err := ReportDatabaseConnectionBudget(pools, 80, 10)
	if err != nil || r.PoolMaximum != 40 || r.PoolMinimum != 4 || !r.WithinBudget || r.Pools[0] != baseline {
		t.Fatal("four-process configuration budget changed", r, err)
	}
	pools[0].MaxConns = 64
	if r.Pools[0].MaxConns != 10 {
		t.Fatal("report aliases caller parameters")
	}
	r, err = ReportDatabaseConnectionBudget(pools, 80, 10)
	if err != nil || r.WithinBudget || r.PoolMaximum != 94 || pools[0].MaxConns != 64 {
		t.Fatal("over-budget diagnostic changed input or claimed fit", r, err)
	}
	for _, bad := range []struct {
		pools          []DatabasePoolSettings
		limit, reserve int32
	}{
		{nil, 80, 10}, {[]DatabasePoolSettings{baseline}, 0, 0}, {[]DatabasePoolSettings{baseline}, 80, 80},
		{[]DatabasePoolSettings{baseline}, 80, -1}, {[]DatabasePoolSettings{{MaxConns: 100}}, 80, 10},
	} {
		if _, err := ReportDatabaseConnectionBudget(bad.pools, bad.limit, bad.reserve); err == nil {
			t.Fatal("invalid budget admitted")
		}
	}
}
