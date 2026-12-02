package platform

import (
	"bytes"
	"context"
	"crypto/rand"
	"encoding/hex"
	"encoding/json"
	"errors"
	"net/url"
	"os"
	"regexp"
	"strconv"
	"testing"
	"time"

	"github.com/jackc/pgx/v5"
	"github.com/jackc/pgx/v5/pgxpool"
)

func pool178Step(t *testing.T, call func(context.Context) error) {
	t.Helper()
	ctx, cancel := context.WithTimeout(context.Background(), 2*time.Second)
	defer cancel()
	if call(ctx) != nil {
		t.Fatal("bounded synthetic pool operation failed")
	}
}

func pool178Rollback(t *testing.T, tx pgx.Tx, parent context.Context) {
	t.Helper()
	ctx, cancel := context.WithTimeout(context.WithoutCancel(parent), 2*time.Second)
	defer cancel()
	if err := tx.Rollback(ctx); err != nil && !errors.Is(err, pgx.ErrTxClosed) && !tx.Conn().IsClosed() {
		t.Error("bounded synthetic rollback failed")
	}
}

func pool178One(ctx context.Context, pool *pgxpool.Pool) error {
	c, err := pool.Acquire(ctx)
	if err != nil {
		return err
	}
	defer c.Release()
	var one int
	if err = c.QueryRow(ctx, "SELECT 1").Scan(&one); err == nil && one != 1 {
		return errors.New("synthetic query oracle differs")
	}
	return err
}

// The channel signals call-start, not a server wait or a queue-position claim.
func pool178Queued(ctx context.Context, pool *pgxpool.Pool, action func(), delay time.Duration) error {
	guard, stop := context.WithTimeout(context.Background(), 2*time.Second)
	defer stop()
	started, done := make(chan struct{}), make(chan error, 1)
	go func() { close(started); done <- pool178One(ctx, pool) }()
	select {
	case <-started:
	case <-guard.Done():
		return guard.Err()
	}
	timer := time.NewTimer(delay)
	defer timer.Stop()
	select {
	case <-timer.C:
		action()
	case <-done:
		return errors.New("synthetic waiter finished before signal")
	case <-guard.Done():
		return guard.Err()
	}
	select {
	case err := <-done:
		return err
	case <-guard.Done():
		return guard.Err()
	}
}

// Only the source-pinned runner supplies these explicit URLs for its new cluster.
// There is no development URL fallback, migration, tuning or production hook.
func TestOptimization178DefaultPoolBoundaries(t *testing.T) {
	if os.Getenv("CP_TEST_ADMIN_URL") == "" {
		t.Skip("isolated native PostgreSQL fixture required")
	}
	parse := func(key, role string) *url.URL {
		u, err := url.Parse(os.Getenv(key))
		if err != nil || u == nil || u.User == nil || os.Getenv("CP_ENV") != "test" ||
			(u.Scheme != "postgresql" && u.Scheme != "postgres") || u.Hostname() != "127.0.0.1" ||
			u.Port() == "" || u.Host != "127.0.0.1:"+u.Port() || u.Path != "/postgres" ||
			u.User.Username() != role || u.RawQuery != "sslmode=disable" || u.Fragment != "" || u.Opaque != "" {
			t.Fatal("refusing non-fixture pool database")
		}
		port, err := strconv.Atoi(u.Port())
		password, explicit := u.User.Password()
		if err != nil || port < 1 || port > 65535 || !explicit || password == "" {
			t.Fatal("explicit fixture endpoint and credentials required")
		}
		return u
	}
	adminURL, appURL := parse("CP_TEST_ADMIN_URL", "postgres"), parse("CP_DATABASE_URL", "copypaste_app")
	if adminURL.Host != appURL.Host {
		t.Fatal("fixture endpoints differ")
	}
	var admin, owner *pgx.Conn
	var pool *pgxpool.Pool
	adminConnection := adminURL.String()
	pool178Step(t, func(ctx context.Context) (err error) { admin, err = pgx.Connect(ctx, adminConnection); return })
	t.Cleanup(func() { pool178Step(t, func(ctx context.Context) error { return admin.Close(ctx) }) })
	var safe bool
	pool178Step(t, func(ctx context.Context) error {
		return admin.QueryRow(ctx, `SELECT current_setting('server_version_num')='180006' AND current_setting('fsync')='on' AND current_setting('synchronous_commit')='on' AND current_setting('full_page_writes')='on'`).Scan(&safe)
	})
	if !safe {
		t.Fatal("fixture version or durability differs")
	}
	var nonce [16]byte
	if _, err := rand.Read(nonce[:]); err != nil {
		t.Fatal("cannot allocate synthetic database identity")
	}
	database := "cp_test_pool178_" + hex.EncodeToString(nonce[:])
	identifier := pgx.Identifier{database}.Sanitize()
	// Register the known-name cleanup before CREATE, including uncertain cancellation.
	t.Cleanup(func() {
		if pool != nil {
			done := make(chan struct{})
			go func() { pool.Close(); close(done) }()
			timer := time.NewTimer(2 * time.Second)
			select {
			case <-done:
			case <-timer.C:
				t.Error("bounded application pool close failed")
			}
			timer.Stop()
		}
		if owner != nil {
			ctx, cancel := context.WithTimeout(context.Background(), 2*time.Second)
			if owner.Close(ctx) != nil {
				t.Error("bounded owner connection close failed")
			}
			cancel()
		}
		if !regexp.MustCompile(`^cp_test_pool178_[0-9a-f]{32}$`).MatchString(database) {
			t.Error("refusing unknown database cleanup")
			return
		}
		pool178Step(t, func(ctx context.Context) error {
			cleanup, err := pgx.Connect(ctx, adminConnection)
			if err != nil {
				return err
			}
			defer cleanup.Close(ctx)
			_, err = cleanup.Exec(ctx, "DROP DATABASE IF EXISTS "+identifier+" WITH (FORCE)")
			return err
		})
	})
	pool178Step(t, func(ctx context.Context) error { _, err := admin.Exec(ctx, "CREATE DATABASE "+identifier); return err })
	adminURL.Path, appURL.Path = "/"+database, "/"+database
	pool178Step(t, func(ctx context.Context) (err error) { owner, err = pgx.Connect(ctx, adminURL.String()); return })
	for _, sql := range []string{
		"CREATE TABLE public.pool178_probe (id integer PRIMARY KEY, payload bytea NOT NULL, writes integer NOT NULL DEFAULT 0)",
		"GRANT USAGE ON SCHEMA public TO copypaste_app",
		"GRANT SELECT, INSERT, UPDATE ON public.pool178_probe TO copypaste_app",
		"INSERT INTO public.pool178_probe(id,payload) VALUES(0,decode('00','hex'))",
	} {
		pool178Step(t, func(ctx context.Context) error { _, err := owner.Exec(ctx, sql); return err })
	}
	for _, key := range []string{"CP_DB_POOL_MAX_CONNS", "CP_DB_POOL_MIN_CONNS", "CP_DB_POOL_MAX_CONN_LIFETIME", "CP_DB_STATEMENT_TIMEOUT", "CP_DB_IDLE_TRANSACTION_TIMEOUT"} {
		t.Setenv(key, "")
	}
	t.Setenv("CP_OBSERVABILITY_ENABLED", "true")
	t.Setenv("CP_OBSERVABILITY_SAMPLE_EVERY", "1") // Must precede OpenDatabase.
	pool178Step(t, func(ctx context.Context) (err error) { pool, err = OpenDatabase(ctx, appURL.String()); return })
	config := pool.Config()
	if config.MaxConns != 10 || config.MinConns != 1 || config.MaxConnLifetime != 30*time.Minute {
		t.Fatal("default pool configuration differs")
	}
	var maxAcquired int32
	track := func(t *testing.T) {
		n := pool.Stat().AcquiredConns()
		if n > maxAcquired {
			maxAcquired = n
		}
		if n > config.MaxConns {
			t.Fatal("pool exceeded default connection bound")
		}
	}
	var statementMS, idleMS int64
	holdAll := func(t *testing.T) ([]*pgxpool.Conn, func()) {
		held := make([]*pgxpool.Conn, 0, config.MaxConns)
		release := func() {
			for i, c := range held {
				if c != nil {
					c.Release()
					held[i] = nil
				}
			}
		}
		t.Cleanup(release)
		for i := int32(0); i < config.MaxConns; i++ {
			var c *pgxpool.Conn
			pool178Step(t, func(ctx context.Context) (err error) { c, err = pool.Acquire(ctx); return })
			held = append(held, c) // Register release before any readback assertion.
			track(t)
			pool178Step(t, func(ctx context.Context) error {
				return c.QueryRow(ctx, `SELECT (extract(epoch FROM current_setting('statement_timeout')::interval)*1000)::bigint,(extract(epoch FROM current_setting('idle_in_transaction_session_timeout')::interval)*1000)::bigint,current_database()=$1 AND current_user='copypaste_app' AND NOT (SELECT rolsuper OR rolcreatedb OR rolcreaterole OR rolreplication OR rolbypassrls FROM pg_roles WHERE rolname=current_user) AND current_setting('server_version_num')='180006' AND current_setting('fsync')='on' AND current_setting('synchronous_commit')='on' AND current_setting('full_page_writes')='on'`, database).Scan(&statementMS, &idleMS, &safe)
			})
			if !safe || statementMS != 15000 || idleMS != 15000 {
				t.Fatal("application default readback differs")
			}
		}
		return held, release
	}
	_, initialRelease := holdAll(t)
	initialRelease() // Verify every application connection before scenarios.
	committedBytes := []byte{0x70, 0x6f, 0x6f, 0x6c, 0x31, 0x37, 0x38, 0x00, 0xff}
	var expectedRows int
	cases := []struct {
		name, scenario, class string
		timeout               time.Duration
	}{
		{"baseline", "baseline", "none", 2 * time.Second},
		{"timeout_100ms", "saturated_timeout", "deadline", 100 * time.Millisecond},
		{"timeout_200ms", "saturated_timeout", "deadline", 200 * time.Millisecond},
		{"cancel", "saturated_cancel", "cancelled", 2 * time.Second},
		{"release", "release_then_success", "none", 2 * time.Second},
		{"statement", "statement_cancel", "deadline", 100 * time.Millisecond},
		{"lock", "lock_wait_cancel", "deadline", 100 * time.Millisecond},
		{"commit", "transaction_commit", "none", 2 * time.Second},
		{"rollback", "transaction_rollback", "cancelled", 2 * time.Second},
	}
	for _, tc := range cases {
		if !t.Run(tc.name, func(t *testing.T) {
			var held []*pgxpool.Conn
			release := func() {}
			if tc.scenario == "saturated_timeout" || tc.scenario == "saturated_cancel" || tc.scenario == "release_then_success" {
				held, release = holdAll(t)
			}
			defer release()
			var locker pgx.Tx
			if tc.scenario == "lock_wait_cancel" {
				pool178Step(t, func(ctx context.Context) (err error) { locker, err = owner.Begin(ctx); return })
				defer pool178Rollback(t, locker, context.Background())
				pool178Step(t, func(ctx context.Context) error {
					_, err := locker.Exec(ctx, "SELECT 1 FROM public.pool178_probe WHERE id=0 FOR UPDATE")
					return err
				})
			}
			ctx, cancel := context.WithTimeout(context.Background(), 2*time.Second)
			defer cancel()
			ctx, request := ObserveRequestDatabase(ctx)
			start := time.Now()
			err := func() error {
				switch tc.scenario {
				case "baseline":
					return pool178One(ctx, pool)
				case "saturated_timeout":
					wait, stop := context.WithTimeout(ctx, tc.timeout)
					defer stop()
					c, err := pool.Acquire(wait)
					if c != nil {
						c.Release()
					}
					return err
				case "saturated_cancel":
					return pool178Queued(ctx, pool, cancel, 100*time.Millisecond)
				case "release_then_success":
					return pool178Queued(ctx, pool, func() { held[0].Release(); held[0] = nil; track(t) }, 150*time.Millisecond)
				case "statement_cancel":
					wait, stop := context.WithTimeout(ctx, tc.timeout)
					defer stop()
					_, err := pool.Exec(wait, "SELECT pg_sleep(0.5)")
					return err
				}
				tx, err := pool.Begin(ctx)
				if err != nil {
					return err
				}
				defer pool178Rollback(t, tx, ctx)
				if tc.scenario == "lock_wait_cancel" {
					wait, stop := context.WithTimeout(ctx, tc.timeout)
					defer stop()
					_, err = tx.Exec(wait, "UPDATE public.pool178_probe SET writes=writes+1 WHERE id=0")
					return err
				}
				id := 1
				if tc.scenario == "transaction_rollback" {
					id = 2
				}
				if _, err = tx.Exec(ctx, "INSERT INTO public.pool178_probe(id,payload) VALUES($1,$2)", id, committedBytes); err != nil {
					return err
				}
				if tc.scenario == "transaction_commit" {
					return tx.Commit(ctx)
				}
				cancel()
				_, err = tx.Exec(ctx, "SELECT 1")
				return err
			}()
			wall := time.Since(start).Nanoseconds()
			release()
			class := "none"
			if errors.Is(err, context.Canceled) {
				class = "cancelled"
			} else if errors.Is(err, context.DeadlineExceeded) {
				class = "deadline"
			} else if err != nil {
				t.Fatal("unexpected synthetic request failure")
			}
			if class != tc.class || wall <= 0 {
				t.Fatal("synthetic request boundary differs")
			}
			metrics := request.Snapshot() // Only this request; no global deltas or SQL-function counts.
			a, s, x := metrics[databaseAcquire], metrics[databaseSQL], metrics[databaseTransaction]
			if a.Observed == 0 || a.Samples != a.Observed || s.Samples != s.Observed || x.Samples != x.Observed ||
				(class == "cancelled" && a.CanceledSamples+s.CanceledSamples == 0) || (class == "deadline" && a.DeadlineSamples+s.DeadlineSamples == 0) {
				t.Fatal("request observation incomplete")
			}
			if tc.scenario == "saturated_timeout" || tc.scenario == "saturated_cancel" {
				if a.ErrorSamples == 0 || s.Observed != 0 {
					t.Fatal("saturated acquire observation differs")
				}
			} else if s.Observed == 0 {
				t.Fatal("SQL client observation missing")
			}
			if (tc.scenario == "transaction_commit" || tc.scenario == "transaction_rollback" || tc.scenario == "lock_wait_cancel") && x.Observed == 0 {
				t.Fatal("transaction client observation missing")
			}
			if tc.scenario == "lock_wait_cancel" {
				pool178Rollback(t, locker, context.Background())
				var writes int
				pool178Step(t, func(ctx context.Context) error {
					return owner.QueryRow(ctx, "SELECT writes FROM public.pool178_probe WHERE id=0").Scan(&writes)
				})
				if writes != 0 {
					t.Fatal("cancelled lock waiter had side effects")
				}
				// One independent explicit command after unlock, never a retry of the failed request.
				pool178Step(t, func(ctx context.Context) error {
					tag, err := pool.Exec(ctx, "UPDATE public.pool178_probe SET writes=writes+1 WHERE id=0")
					if err == nil && tag.RowsAffected() != 1 {
						return errors.New("synthetic update oracle differs")
					}
					return err
				})
				pool178Step(t, func(ctx context.Context) error {
					return owner.QueryRow(ctx, "SELECT writes FROM public.pool178_probe WHERE id=0").Scan(&writes)
				})
				if writes != 1 {
					t.Fatal("independent write oracle differs")
				}
			}
			if tc.scenario == "transaction_commit" {
				expectedRows = 1
			}
			var rows int
			var absent bool
			var payload []byte
			pool178Step(t, func(ctx context.Context) error {
				return owner.QueryRow(ctx, "SELECT count(*) FILTER (WHERE id=1),count(*) FILTER (WHERE id=2)=0 FROM public.pool178_probe").Scan(&rows, &absent)
			})
			if rows != expectedRows || !absent {
				t.Fatal("commit or rollback row oracle differs")
			}
			if rows == 1 {
				pool178Step(t, func(ctx context.Context) error {
					return owner.QueryRow(ctx, "SELECT payload FROM public.pool178_probe WHERE id=1").Scan(&payload)
				})
				if !bytes.Equal(payload, committedBytes) {
					t.Fatal("committed byte oracle differs")
				}
			}
			_, recoveredRelease := holdAll(t)
			recoveredRelease()
			pool178Step(t, func(ctx context.Context) error { return pool178One(ctx, pool) })
			track(t)
			recovered := pool.Stat().AcquiredConns() == 0 && maxAcquired <= config.MaxConns
			if !recovered {
				t.Fatal("pool did not recover")
			}
			raw, err := json.Marshal(map[string]any{
				"kind": "pool_boundary", "scenario": tc.scenario, "max_conns": config.MaxConns, "min_conns": config.MinConns, "statement_timeout_ms": statementMS, "idle_timeout_ms": idleMS,
				"observed_acquires": a.Observed, "error_acquires": a.ErrorSamples, "observed_sql": s.Observed, "error_sql": s.ErrorSamples, "observed_transactions": x.Observed,
				"wall_ns": wall, "error_class": class, "rows_committed": rows, "rollback_absent": absent, "pool_recovered": recovered,
			})
			if err != nil {
				t.Fatal("cannot encode bounded measurement")
			}
			t.Log("MEASUREMENT178 " + string(raw))
		}) {
			break
		}
	}
	if maxAcquired != config.MaxConns {
		t.Fatal("default saturation was not reached")
	}
}
