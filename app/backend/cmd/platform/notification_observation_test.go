package main

import (
	"bytes"
	"context"
	"encoding/json"
	"errors"
	"log/slog"
	"reflect"
	"strings"
	"testing"
	"time"

	"copypaste.hk/platform/internal/jobqueue"
	"copypaste.hk/platform/internal/notification"
)

func TestNotificationObservationDefaultOffAndCurrentDescriptor(t *testing.T) {
	var logs bytes.Buffer
	logger := slog.New(slog.NewJSONHandler(&logs, nil))
	calls := 0
	consumer := notification.Consumer()
	reader := func(ctx context.Context, options jobqueue.ConsumerLagOptions) (jobqueue.ConsumerLagSnapshot, error) {
		calls++
		if !options.Enabled || options.Consumer.Name != consumer.Name || !reflect.DeepEqual(options.Consumer.EventTypes, consumer.EventTypes) || options.Consumer.SchemaVersion != consumer.SchemaVersion || options.DegradedAfter != 5*time.Minute {
			t.Fatal("actual notification descriptor or threshold changed")
		}
		deadline, ok := ctx.Deadline()
		if !ok || time.Until(deadline) > time.Second || time.Until(deadline) <= 0 {
			t.Fatal("observer did not bound its database wait")
		}
		return jobqueue.ConsumerLagSnapshot{Consumer: consumer.Name, State: "unknown"}, nil
	}
	off, err := notificationObservation(false, consumer, reader, logger)
	if err != nil {
		t.Fatal("default-off adapter rejected actual descriptor")
	}
	for i := 0; i < 100; i++ {
		if off.Sample(context.Background()) {
			t.Fatal("default-off observer attempted sampling")
		}
	}
	if calls != 0 || logs.Len() != 0 {
		t.Fatal("default-off adapter performed observational work")
	}
	on, err := notificationObservation(true, consumer, reader, logger)
	if err != nil {
		t.Fatal("opt-in adapter rejected actual descriptor")
	}
	if !on.Sample(context.Background()) || calls != 1 {
		t.Fatal("enabled adapter did not sample exact registered consumer")
	}
	for i := 0; i < 100; i++ {
		if on.Sample(context.Background()) {
			t.Fatal("busy worker loop bypassed one-minute due guard")
		}
	}
	if calls != 1 {
		t.Fatal("consumer observation retried in a busy loop")
	}
	var record map[string]any
	if json.Unmarshal(logs.Bytes(), &record) != nil || record["msg"] != "consumer_observation" || record["consumer"] != consumer.Name || record["source_state"] != "unknown" {
		t.Fatal("notification observation identity or unknown semantics changed")
	}
	for _, private := range []string{"payload", "organization", "job_id", "event_id", "SQL", "fixture-secret"} {
		if strings.Contains(logs.String(), private) {
			t.Fatal("consumer snapshot leaked private labels")
		}
	}
}

func TestNotificationObservationReadErrorDoesNotBecomeHeartbeat(t *testing.T) {
	var logs bytes.Buffer
	logger := slog.New(slog.NewJSONHandler(&logs, nil))
	c := notification.Consumer()
	o, err := notificationObservation(true, c, func(context.Context, jobqueue.ConsumerLagOptions) (jobqueue.ConsumerLagSnapshot, error) {
		return jobqueue.ConsumerLagSnapshot{Consumer: c.Name, State: "observed", Pending: 999}, errors.New("fixture-secret SQL private")
	}, logger)
	if err != nil || !o.Sample(context.Background()) {
		t.Fatal("error fixture did not attempt sample")
	}
	var row map[string]any
	if json.Unmarshal(logs.Bytes(), &row) != nil || row["sample_status"] != "error" || row["source_state"] != "unknown" {
		t.Fatal("read error invented a healthy or successful progress observation")
	}
	if _, exists := row["pending"]; exists || strings.Contains(logs.String(), "fixture-secret") {
		t.Fatal("read error published partial counters or raw error")
	}
	cancelled, stop := context.WithCancel(context.Background())
	stop()
	before := logs.Len()
	o.Sample(cancelled)
	if logs.Len() != before {
		t.Fatal("cancelled worker fabricated a new pulse")
	}
}
