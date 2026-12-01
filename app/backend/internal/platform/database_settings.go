package platform

import (
	"errors"
	"fmt"
	"os"
	"strconv"
	"time"
)

// DatabasePoolSettings are per-process limits, not a hardware sizing policy.
// Acquire waits retain their caller's context; the deadlines below are PostgreSQL
// statement and idle-in-transaction limits, not an automatic command retry.
type DatabasePoolSettings struct {
	MaxConns               int32
	MinConns               int32
	MaxConnLifetime        time.Duration
	StatementTimeout       time.Duration
	IdleTransactionTimeout time.Duration
}

func defaultDatabasePoolSettings() DatabasePoolSettings {
	return DatabasePoolSettings{MaxConns: 10, MinConns: 1, MaxConnLifetime: 30 * time.Minute,
		StatementTimeout: 15 * time.Second, IdleTransactionTimeout: 15 * time.Second}
}

// LoadDatabasePoolSettings reads explicit deployment overrides only. Invalid
// input fails closed and errors never echo an environment value or connection.
func LoadDatabasePoolSettings() (DatabasePoolSettings, error) {
	return databasePoolSettings(os.Getenv)
}

func databasePoolSettings(getenv func(string) string) (DatabasePoolSettings, error) {
	s := defaultDatabasePoolSettings()
	for _, field := range []struct {
		name     string
		target   *int32
		min, max int64
	}{
		{"CP_DB_POOL_MAX_CONNS", &s.MaxConns, 1, 64},
		{"CP_DB_POOL_MIN_CONNS", &s.MinConns, 0, 64},
	} {
		if value := getenv(field.name); value != "" {
			n, err := strconv.ParseInt(value, 10, 32)
			if err != nil || n < field.min || n > field.max {
				return s, fmt.Errorf("%s must be an integer between %d and %d", field.name, field.min, field.max)
			}
			*field.target = int32(n)
		}
	}
	for _, field := range []struct {
		name     string
		target   *time.Duration
		min, max time.Duration
	}{
		{"CP_DB_POOL_MAX_CONN_LIFETIME", &s.MaxConnLifetime, time.Minute, 24 * time.Hour},
		{"CP_DB_STATEMENT_TIMEOUT", &s.StatementTimeout, time.Second, time.Minute},
		{"CP_DB_IDLE_TRANSACTION_TIMEOUT", &s.IdleTransactionTimeout, time.Second, time.Minute},
	} {
		if value := getenv(field.name); value != "" {
			d, err := time.ParseDuration(value)
			if err != nil || d < field.min || d > field.max || d%time.Millisecond != 0 {
				return s, fmt.Errorf("%s must be a whole-millisecond duration between %s and %s", field.name, field.min, field.max)
			}
			*field.target = d
		}
	}
	return s, s.validate()
}

func (s DatabasePoolSettings) validate() error {
	if s.MaxConns < 1 || s.MaxConns > 64 || s.MinConns < 0 || s.MinConns > s.MaxConns ||
		s.MaxConnLifetime < time.Minute || s.MaxConnLifetime > 24*time.Hour ||
		s.StatementTimeout < time.Second || s.StatementTimeout > time.Minute || s.StatementTimeout%time.Millisecond != 0 ||
		s.IdleTransactionTimeout < time.Second || s.IdleTransactionTimeout > time.Minute || s.IdleTransactionTimeout%time.Millisecond != 0 {
		return errors.New("invalid bounded database pool settings; minimum connections must not exceed maximum")
	}
	return nil
}

type DatabaseConnectionBudget struct {
	Pools                  []DatabasePoolSettings
	PoolMaximum            int64
	PoolMinimum            int64
	DatabaseMaxConnections int32
	ReservedConnections    int32
	WithinBudget           bool
}

// ReportDatabaseConnectionBudget is a pure read-only diagnostic. Pass the exact
// settings of API and each enabled worker, plus independently read PostgreSQL
// max_connections and a reviewed reserve for migrations/admin/other consumers.
// It neither reads hardware nor changes settings nor claims observed utilization.
func ReportDatabaseConnectionBudget(pools []DatabasePoolSettings, databaseMaxConnections, reserved int32) (DatabaseConnectionBudget, error) {
	r := DatabaseConnectionBudget{DatabaseMaxConnections: databaseMaxConnections, ReservedConnections: reserved}
	if len(pools) < 1 || len(pools) > 32 || databaseMaxConnections < 1 || reserved < 0 || reserved >= databaseMaxConnections {
		return r, errors.New("database budget requires 1 to 32 pools and an explicit valid connection limit and reserve")
	}
	for _, pool := range pools {
		if err := pool.validate(); err != nil {
			return r, err
		}
		r.PoolMaximum += int64(pool.MaxConns)
		r.PoolMinimum += int64(pool.MinConns)
	}
	r.Pools = append([]DatabasePoolSettings(nil), pools...)
	r.WithinBudget = r.PoolMaximum+int64(reserved) <= int64(databaseMaxConnections)
	return r, nil
}
