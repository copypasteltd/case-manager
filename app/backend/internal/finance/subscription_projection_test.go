package finance

import (
	"encoding/json"
	"errors"
	"fmt"
	"reflect"
	"testing"
	"time"

	"copypaste.hk/platform/internal/core"
	"github.com/jackc/pgx/v5"
)

type subscriptionProjectionRow struct {
	values []any
	err    error
	scans  int
}

func (r *subscriptionProjectionRow) Scan(dest ...any) error {
	r.scans++
	if r.err != nil {
		return r.err
	}
	if len(dest) != len(r.values) {
		return fmt.Errorf("projection columns: got %d destinations for %d values", len(dest), len(r.values))
	}
	for i, value := range r.values {
		target := reflect.ValueOf(dest[i]).Elem()
		if value == nil {
			switch target.Kind() {
			case reflect.Pointer, reflect.Slice:
				target.SetZero()
				continue
			default:
				return fmt.Errorf("NULL projection at column %d", i)
			}
		}
		source := reflect.ValueOf(value)
		if !source.Type().AssignableTo(target.Type()) {
			return fmt.Errorf("projection type at column %d", i)
		}
		target.Set(source)
	}
	return nil
}

func subscriptionProjectionValues(t *testing.T, zone string) (Subscription, []any) {
	t.Helper()
	first, cancel, paused, project := "2026-03-08", "2026-04-01", "2026-03-09", core.NewID()
	one, cycle := 1, "custom"
	sub := Subscription{ID: core.NewID(), Version: 7, SourceKey: "synthetic:" + core.NewID(), ProjectID: &project, CreatorID: core.NewID(), Classification: "internal", State: "cancelled", CurrentRevisionID: core.NewID(), CancelEffectiveOn: &cancel, PausedOn: &paused, CreatedAt: time.Date(2026, 3, 7, 8, 0, 0, 0, time.UTC), UpdatedAt: time.Date(2026, 3, 10, 9, 0, 0, 0, time.UTC)}
	sub.SubscriptionContent = SubscriptionContent{Product: "Synthetic private projection", Category: "scheduler176", Timezone: zone, FirstChargeDate: &first, Cycle: &cycle, CustomIntervalDays: &one, RenewalMode: "manual", ReminderDays: []int{0, 7}, VendorState: "unknown", Prices: []SubscriptionPriceInput{{EffectiveFrom: first, Currency: "HKD", Amount: "1", Plan: "Fixed daily"}}}
	payload, err := json.Marshal(sub.SubscriptionContent)
	if err != nil {
		t.Fatal(err)
	}
	sub.ContentHash = core.Digest(payload)
	return sub, []any{sub.ID, sub.Version, sub.SourceKey, sub.ProjectID, sub.CreatorID, sub.Classification, sub.State, sub.CurrentRevisionID, sub.ContentHash, payload, sub.CancelEffectiveOn, sub.PausedOn, sub.CreatedAt, sub.UpdatedAt}
}

func TestSubscriptionProjectionScanner(t *testing.T) {
	// Separate candidates carry their own org/control; no process/request cache
	// may associate the second subscription with the first one's projection.
	for i, zone := range []string{"Asia/Hong_Kong", "America/Los_Angeles", "Pacific/Kiritimati"} {
		t.Run(zone, func(t *testing.T) {
			want, values := subscriptionProjectionValues(t, zone)
			org, control := core.NewID(), int64(i+2)
			row := &subscriptionProjectionRow{values: append(values, org, control)}
			got, err := scanSubscriptionSchedulerCandidate(row)
			if err != nil || row.scans != 1 || got.OrgID != org || got.ControlVersion != control || !reflect.DeepEqual(got.Subscription, want) {
				t.Fatal("private projection lost subscription/org/control fields", got, row.scans, err)
			}
			shared := &subscriptionProjectionRow{values: values}
			original, err := scanSubscription(shared)
			if err != nil || shared.scans != 1 || !reflect.DeepEqual(original, got.Subscription) {
				t.Fatal("shared subscription scanner contract changed", original, err)
			}
		})
	}
}

func TestSubscriptionProjectionErrors(t *testing.T) {
	_, values := subscriptionProjectionValues(t, "Asia/Hong_Kong")
	values = append(values, core.NewID(), int64(2))
	sentinel := errors.New("synthetic scan failure")
	row := &subscriptionProjectionRow{err: sentinel}
	if _, err := scanSubscriptionSchedulerCandidate(row); !errors.Is(err, sentinel) || row.scans != 1 {
		t.Fatal("scan error was hidden", err)
	}
	if _, err := scanSubscriptionSchedulerCandidate(&subscriptionProjectionRow{err: pgx.ErrNoRows}); core.PublicError(err).Code != "RESOURCE_NOT_FOUND" {
		t.Fatal("missing row lost shared database error mapping", err)
	}
	for _, tc := range []struct {
		name   string
		change func([]any) []any
	}{
		{"missing suffix", func(v []any) []any { return v[:14] }},
		{"extra column", func(v []any) []any { return append(v, "unexpected") }},
		{"NULL organization", func(v []any) []any { v[14] = nil; return v }},
		{"NULL control", func(v []any) []any { v[15] = nil; return v }},
		{"wrong control type", func(v []any) []any { v[15] = "2"; return v }},
		{"invalid JSON", func(v []any) []any { v[9] = []byte("{"); return v }},
	} {
		t.Run(tc.name, func(t *testing.T) {
			copyValues := append([]any(nil), values...)
			row := &subscriptionProjectionRow{values: tc.change(copyValues)}
			if _, err := scanSubscriptionSchedulerCandidate(row); err == nil || row.scans != 1 {
				t.Fatal("invalid private candidate was accepted", err)
			}
		})
	}
}
