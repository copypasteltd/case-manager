package jobqueue

import (
	"context"
	"net/url"
	"os"
	"strings"
	"testing"
	"time"

	"copypaste.hk/platform/internal/core"
	"copypaste.hk/platform/internal/platform"
	"github.com/jackc/pgx/v5"
	"github.com/jackc/pgx/v5/pgxpool"
)

// This bounded fixture creates only the four tables read by ConsumerLag. It is
// intentionally not a full migration replay: the observer contract is a
// read-only queue aggregate, and the native runner already owns the isolated
// PostgreSQL process.
func newConsumerObserverMinimalPGFixture(t *testing.T) *pgxpool.Pool {
	t.Helper()
	connection := os.Getenv("CP_TEST_ADMIN_URL")
	parsed, err := url.Parse(connection)
	if os.Getenv("CP_ENV") != "test" || err != nil || parsed.Hostname() != "127.0.0.1" || parsed.Path != "/postgres" || parsed.Port() == "" {
		t.Fatal("observer fixture requires explicit loopback admin")
	}
	ctx, cancel := context.WithTimeout(context.Background(), 30*time.Second)
	defer cancel()
	admin, err := pgx.Connect(ctx, connection)
	if err != nil {
		t.Fatal("observer admin connection failed")
	}
	defer admin.Close(context.Background())
	name := "cp_observer179_" + strings.ReplaceAll(core.NewID(), "-", "")
	if _, err = admin.Exec(ctx, "CREATE DATABASE "+pgx.Identifier{name}.Sanitize()); err != nil {
		t.Fatal("observer database create failed")
	}
	t.Cleanup(func() {
		cleanup, stop := context.WithTimeout(context.Background(), 30*time.Second)
		defer stop()
		conn, e := pgx.Connect(cleanup, connection)
		if e != nil {
			t.Error("observer cleanup connection failed")
			return
		}
		defer conn.Close(cleanup)
		if !strings.HasPrefix(name, "cp_observer179_") {
			t.Error("unsafe observer cleanup")
			return
		}
		if _, e = conn.Exec(cleanup, "DROP DATABASE "+pgx.Identifier{name}.Sanitize()+" WITH (FORCE)"); e != nil {
			t.Error("observer database drop failed")
		}
	})
	parsed.Path = "/" + name
	pool, err := platform.OpenDatabase(ctx, parsed.String())
	if err != nil {
		t.Fatal("observer pool open failed")
	}
	schema := "CREATE TABLE organizations(id uuid PRIMARY KEY,name text NOT NULL);" +
		"CREATE TABLE outbox_events(id uuid PRIMARY KEY,org_id uuid NOT NULL,event_type text NOT NULL,schema_version integer NOT NULL,aggregate_type text NOT NULL,aggregate_id uuid NOT NULL,aggregate_version integer NOT NULL,payload jsonb NOT NULL,request_id text NOT NULL,occurred_at timestamptz NOT NULL,published_at timestamptz);" +
		"CREATE TABLE jobs(id uuid PRIMARY KEY,org_id uuid NOT NULL,kind text NOT NULL,lane text NOT NULL,dedup_key text NOT NULL,payload jsonb NOT NULL,state text NOT NULL,available_at timestamptz NOT NULL,lease_until timestamptz,lease_owner text,updated_at timestamptz NOT NULL);" +
		"CREATE TABLE processed_events(consumer text NOT NULL,event_id uuid NOT NULL,result_ref uuid,processed_at timestamptz NOT NULL,PRIMARY KEY(consumer,event_id));"
	if _, err = pool.Exec(ctx, schema); err != nil {
		pool.Close()
		t.Fatal("observer minimal schema failed")
	}
	t.Cleanup(pool.Close)
	return pool
}
