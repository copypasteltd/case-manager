package platform

import (
	"context"
	"encoding/json"
	"net/url"
	"os"
	"strings"
	"testing"
)

// The collector owns this loopback PG18 fixture. No production database or
// migration is touched; data statements are read-only and transactions bounded.
func TestDatabaseObservationPostgreSQL(t *testing.T) {
	connection := os.Getenv("CP_DATABASE_URL")
	if os.Getenv("CP_TEST_ADMIN_URL") == "" {
		t.Skip("isolated native PostgreSQL fixture required")
	}
	parsed, err := url.Parse(connection)
	if err != nil || os.Getenv("CP_ENV") != "test" || parsed.Hostname() != "127.0.0.1" || parsed.Port() == "" || parsed.Path != "/postgres" {
		t.Fatal("refusing non-fixture observation database")
	}
	t.Setenv("CP_OBSERVABILITY_ENABLED", "true")
	t.Setenv("CP_OBSERVABILITY_SAMPLE_EVERY", "1")
	for _, name := range []string{"CP_DB_POOL_MAX_CONNS", "CP_DB_POOL_MIN_CONNS", "CP_DB_POOL_MAX_CONN_LIFETIME", "CP_DB_STATEMENT_TIMEOUT", "CP_DB_IDLE_TRANSACTION_TIMEOUT"} {
		t.Setenv(name, "")
	}
	ctx := context.Background()
	pool, err := OpenDatabase(ctx, connection)
	if err != nil {
		t.Fatal("cannot open isolated observed pool", err)
	}
	defer pool.Close()
	ctx, request := ObserveRequestDatabase(ctx)
	var value, statement, idle string
	if err = pool.QueryRow(ctx, "SELECT $1::text,current_setting('statement_timeout'),current_setting('idle_in_transaction_session_timeout')", "synthetic-secret-argument").Scan(&value, &statement, &idle); err != nil {
		t.Fatal(err)
	}
	if value != "synthetic-secret-argument" || statement != "15s" || idle != "15s" {
		t.Fatal("default connection policy changed", statement, idle)
	}
	tx, err := pool.Begin(ctx)
	if err != nil {
		t.Fatal(err)
	}
	if _, err = tx.Exec(ctx, "SELECT 1"); err != nil {
		t.Fatal(err)
	}
	if err = tx.Commit(ctx); err != nil {
		t.Fatal(err)
	}
	tx, err = pool.Begin(ctx)
	if err != nil {
		t.Fatal(err)
	}
	if _, err = tx.Exec(ctx, "SELECT 1"); err != nil {
		t.Fatal(err)
	}
	if err = tx.Rollback(ctx); err != nil {
		t.Fatal(err)
	}
	observed := ReadDatabaseObservation(pool)
	if !observed.Enabled || observed.SampleEvery != 1 {
		t.Fatal("opt-in observation not connected")
	}
	counts := map[string]uint64{}
	for _, m := range observed.Metrics {
		counts[m.Operation] = m.Samples
	}
	if counts["pool_acquire"] == 0 || counts["sql_client"] == 0 || counts["transaction_client"] < 2 {
		t.Fatal("actual pool/SQL/transaction callbacks not observed", counts)
	}
	raw, _ := json.Marshal(struct {
		Pool    DatabaseObservationSnapshot
		Request [5]DatabaseDurationMetric
	}{observed, request.Snapshot()})
	for _, secret := range []string{"synthetic-secret-argument", "SELECT", "postgresql://", connection} {
		if strings.Contains(string(raw), secret) {
			t.Fatal("observations retained private query data")
		}
	}
}
