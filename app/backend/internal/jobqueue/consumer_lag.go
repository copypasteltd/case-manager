package jobqueue

import (
	"context"
	"errors"
	"time"

	"copypaste.hk/platform/internal/core"
	"github.com/jackc/pgx/v5"
)

// ConsumerLagOptions must come from the enabled service's actual Consumer
// descriptor. This helper never discovers/guesses enabled consumers from events.
// DegradedAfter is an explicit operational threshold, not an invented SLO.
type ConsumerLagOptions struct {
	Enabled       bool
	Consumer      Consumer
	DegradedAfter time.Duration
}

// ConsumerLagSnapshot is a cross-organization operational aggregate for trusted
// local diagnostics only. Do not expose it as a public/ordinary business API.
// It contains no payload, organization, event/job/resource identity or SQL.
// "observed" means a snapshot exists, not a heartbeat or end-to-end delivery.
type ConsumerLagSnapshot struct {
	Consumer             string
	State                string
	ObservedAt           *time.Time
	Pending              int64
	Processed            int64
	OldestPendingAt      *time.Time
	OldestPendingAge     time.Duration
	LastProcessedAt      *time.Time
	Queued               int64
	Running              int64
	RetryWait            int64
	Dead                 int64
	Succeeded            int64
	Cancelled            int64
	ExpiredLeases        int64
	OldestRunnableAt     *time.Time
	ClaimDelay           time.Duration
	LastJobSucceededAt   *time.Time
	MissingJobReferences int64
}

type consumerLagQuerier interface {
	QueryRow(context.Context, string, ...any) pgx.Row
}

const consumerLagSQL = `WITH relevant AS MATERIALIZED (
    SELECT e.id,e.occurred_at,p.processed_at,p.result_ref
    FROM outbox_events e LEFT JOIN processed_events p ON p.consumer=$1 AND p.event_id=e.id
    WHERE e.event_type=ANY($2::text[])
), progress AS (
    SELECT count(*) FILTER(WHERE processed_at IS NULL) AS pending,
        count(*) FILTER(WHERE processed_at IS NOT NULL) AS processed,
        min(occurred_at) FILTER(WHERE processed_at IS NULL) AS oldest_pending,
        max(processed_at) AS last_processed,
        count(*) FILTER(WHERE processed_at IS NOT NULL AND
            (result_ref IS NULL OR NOT EXISTS(SELECT 1 FROM jobs j WHERE j.id=relevant.result_ref))) AS missing_jobs
    FROM relevant
), linked_jobs AS (
    SELECT DISTINCT j.id,j.state,j.available_at,j.lease_until,j.updated_at
    FROM jobs j JOIN relevant r ON r.result_ref=j.id WHERE r.processed_at IS NOT NULL
), job_progress AS (
    SELECT count(*) FILTER(WHERE state='queued') AS queued,
        count(*) FILTER(WHERE state='running') AS running,
        count(*) FILTER(WHERE state='retry_wait') AS retry_wait,
        count(*) FILTER(WHERE state='dead') AS dead,
        count(*) FILTER(WHERE state='succeeded') AS succeeded,
        count(*) FILTER(WHERE state='cancelled') AS cancelled,
        count(*) FILTER(WHERE state='running' AND lease_until<=statement_timestamp()) AS expired_leases,
        min(available_at) FILTER(WHERE state IN ('queued','retry_wait') AND available_at<=statement_timestamp()) AS oldest_runnable,
        max(updated_at) FILTER(WHERE state='succeeded') AS last_succeeded
    FROM linked_jobs
)
SELECT statement_timestamp(),pending,processed,oldest_pending,last_processed,
    queued,running,retry_wait,dead,succeeded,cancelled,expired_leases,oldest_runnable,last_succeeded,missing_jobs
FROM progress CROSS JOIN job_progress`

// ConsumerLag performs one read-only, unlocked statement with a <=5s caller
// deadline. Every consumer uses its own processed_events identity; published_at
// is deliberately irrelevant. Unsupported event schemas still count pending
// until DispatchOne records its ordinary rejected/dead result.
// This helper does not enqueue/claim/update/mark-published, invoke Build, or
// alter queue idempotency, leases, fences or transaction boundaries.
func (q Queue) ConsumerLag(ctx context.Context, options ConsumerLagOptions) (ConsumerLagSnapshot, error) {
	var db consumerLagQuerier
	if q.DB != nil {
		db = q.DB
	}
	return readConsumerLag(ctx, db, options)
}

func validateConsumerLag(options ConsumerLagOptions) error {
	c := options.Consumer
	if !identifier.MatchString(c.Name) {
		return core.Invalid("consumer", "事件消费者配置无效")
	}
	if !options.Enabled {
		return nil
	}
	if c.SchemaVersion < 1 || c.SchemaVersion > 10000 || len(c.EventTypes) < 1 || len(c.EventTypes) > 64 || options.DegradedAfter < time.Second || options.DegradedAfter > 24*time.Hour {
		return core.Invalid("consumer", "启用消费者必须指定事件范围与1秒至24小时观察阈值")
	}
	seen := make(map[string]bool, len(c.EventTypes))
	for _, kind := range c.EventTypes {
		if !identifier.MatchString(kind) || seen[kind] {
			return core.Invalid("event_type", "事件类型无效或重复")
		}
		seen[kind] = true
	}
	return nil
}

func readConsumerLag(ctx context.Context, db consumerLagQuerier, options ConsumerLagOptions) (ConsumerLagSnapshot, error) {
	r := ConsumerLagSnapshot{State: "unknown"}
	if err := validateConsumerLag(options); err != nil {
		return r, err
	}
	r.Consumer = options.Consumer.Name
	if !options.Enabled {
		r.State = "disabled"
		return r, nil
	}
	if db == nil {
		return r, errors.New("consumer lag database is unavailable")
	}
	ctx, cancel := context.WithTimeout(ctx, 5*time.Second)
	defer cancel()
	var observed time.Time
	err := db.QueryRow(ctx, consumerLagSQL, options.Consumer.Name, options.Consumer.EventTypes).Scan(
		&observed, &r.Pending, &r.Processed, &r.OldestPendingAt, &r.LastProcessedAt,
		&r.Queued, &r.Running, &r.RetryWait, &r.Dead, &r.Succeeded, &r.Cancelled, &r.ExpiredLeases,
		&r.OldestRunnableAt, &r.LastJobSucceededAt, &r.MissingJobReferences)
	if err != nil {
		// Do not return partly scanned counters as a successful empty backlog.
		return ConsumerLagSnapshot{Consumer: r.Consumer, State: "unknown"}, err
	}
	r.ObservedAt = &observed
	r.OldestPendingAge = consumerLagAge(observed, r.OldestPendingAt)
	r.ClaimDelay = consumerLagAge(observed, r.OldestRunnableAt)
	r.State = "observed"
	if r.LastProcessedAt == nil && r.Pending == 0 || r.MissingJobReferences != 0 {
		r.State = "unknown"
	}
	if r.OldestPendingAge >= options.DegradedAfter || r.ClaimDelay >= options.DegradedAfter || r.ExpiredLeases != 0 || r.Dead != 0 {
		r.State = "degraded"
	}
	return r, nil
}

func consumerLagAge(observed time.Time, since *time.Time) time.Duration {
	if since == nil || since.After(observed) {
		return 0
	}
	return observed.Sub(*since)
}
