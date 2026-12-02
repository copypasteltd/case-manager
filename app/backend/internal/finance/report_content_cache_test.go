package finance

import (
	"bytes"
	"context"
	"encoding/json"
	"errors"
	"fmt"
	"runtime"
	"sync"
	"sync/atomic"
	"testing"
	"time"

	"copypaste.hk/platform/internal/core"
)

func reportCacheTestToken(id string, content []byte) reportContentToken {
	return reportContentToken{orgID: "synthetic-org", exportID: id, snapshotSHA: core.Digest([]byte("synthetic snapshot")), csvSHA: core.Digest(content), length: int64(len(content)), expires: time.Now().Add(time.Hour).UTC()}
}
func reportCacheTestError(t *testing.T, err error, code string) {
	t.Helper()
	if err == nil || core.PublicError(err).Code != code {
		t.Fatalf("expected %s, got %v", code, err)
	}
}
func reportCacheTestUntil(t *testing.T, condition func() bool) {
	t.Helper()
	deadline := time.Now().Add(time.Second)
	for !condition() {
		if time.Now().After(deadline) {
			t.Fatal("bounded cache synchronization timed out")
		}
		runtime.Gosched()
	}
}

func TestReportContentCacheGoldenAndNoAliases(t *testing.T) {
	want := optimization175RequireCSVGolden(t)
	token := reportCacheTestToken("golden", want)
	cache := newReportContentCache()
	var renders int
	render := func() ([]byte, error) {
		renders++
		return reportCSVWithLimit(optimization175CSVGoldenSnapshot(), len(want))
	}
	full, err := cache.copyContent(context.Background(), token, render, 0, 0, true)
	if err != nil || !bytes.Equal(full, want) {
		t.Fatal("cold cache changed golden", err)
	}
	full[0] ^= 0xff
	part, err := cache.copyContent(context.Background(), token, render, 1, 37, false)
	if err != nil || !bytes.Equal(part, want[1:38]) {
		t.Fatal("full caller mutated resident bytes", err)
	}
	part[0] ^= 0xff
	again, err := cache.copyContent(context.Background(), token, render, 0, 0, true)
	if err != nil || !bytes.Equal(again, want) || renders != 1 {
		t.Fatal("range alias or warm render", err)
	}
	stats := cache.stats()
	if stats.entries != 1 || stats.residentBytes != int64(len(want)) || stats.inflight != 0 || stats.renderCalls != 1 || stats.hits != 2 {
		t.Fatal("cache accounting", stats)
	}
	_, err = cache.copyContent(context.Background(), token, render, len(want), 1, false)
	reportCacheTestError(t, err, "EXPORT_RANGE_INVALID")
	_, err = cache.copyContent(context.Background(), token, render, 0, (512<<10)+1, false)
	if err == nil {
		t.Fatal("oversize range accepted")
	}
}

func TestReportContentCacheLRUTTLAndRestart(t *testing.T) {
	cache := newReportContentCache()
	now := time.Now().UTC()
	cache.now = func() time.Time { return now }
	content := []byte("bounded synthetic CSV")
	render := func() ([]byte, error) { return append([]byte(nil), content...), nil }
	tokens := make([]reportContentToken, 9)
	for i := 0; i < 8; i++ {
		tokens[i] = reportCacheTestToken(fmt.Sprint(i), content)
		if _, err := cache.copyContent(context.Background(), tokens[i], render, 0, 1, false); err != nil {
			t.Fatal(err)
		}
	}
	if _, err := cache.copyContent(context.Background(), tokens[0], render, 0, 1, false); err != nil {
		t.Fatal(err)
	}
	tokens[8] = reportCacheTestToken("8", content)
	if _, err := cache.copyContent(context.Background(), tokens[8], render, 0, 1, false); err != nil {
		t.Fatal(err)
	}
	cache.mu.Lock()
	oldestGone := cache.entries[tokens[1]] == nil && cache.entries[tokens[0]] != nil
	cache.mu.Unlock()
	if !oldestGone || cache.stats().entries != reportCacheEntries {
		t.Fatal("LRU did not preserve recent content")
	}
	now = now.Add(reportCacheTTL + time.Second)
	if _, err := cache.copyContent(context.Background(), tokens[0], render, 0, 1, false); err != nil {
		t.Fatal(err)
	}
	if cache.stats().renderCalls != 10 || cache.stats().entries != 1 {
		t.Fatal("resource TTL did not reclaim bytes")
	}
	restarted := newReportContentCache()
	if restarted.stats().entries != 0 {
		t.Fatal("cache survived new service lifetime")
	}
}

func TestReportContentCacheResidentAndInflightBudgets(t *testing.T) {
	cache := newReportContentCache()
	content := bytes.Repeat([]byte("x"), reportCacheEntryBytes)
	for i := 0; i < 5; i++ {
		token := reportCacheTestToken(fmt.Sprint(i), content)
		if _, err := cache.copyContent(context.Background(), token, func() ([]byte, error) { return bytes.Clone(content), nil }, 0, 1, false); err != nil {
			t.Fatal(err)
		}
		stats := cache.stats()
		if stats.residentBytes > reportCacheResidentBytes || stats.entries > reportCacheEntries {
			t.Fatal("resident budget exceeded", stats)
		}
	}
	if cache.stats().residentBytes != reportCacheResidentBytes || cache.stats().entries != 4 {
		t.Fatal("byte-budget LRU failed")
	}

	started := make(chan struct{}, 2)
	release := make(chan struct{})
	errorsOut := make(chan error, 2)
	for i := 0; i < 2; i++ {
		token := reportCacheTestToken(fmt.Sprintf("flight%d", i), content)
		go func() {
			_, err := cache.copyContent(context.Background(), token, func() ([]byte, error) { started <- struct{}{}; <-release; return bytes.Clone(content), nil }, 0, 1, false)
			errorsOut <- err
		}()
	}
	<-started
	<-started
	stats := cache.stats()
	if stats.inflight != 2 || stats.inflightBytes != 2*reportCacheEntryBytes || stats.residentBytes+stats.inflightBytes > 96<<20 {
		t.Fatal("combined byte reservations exceeded", stats)
	}
	_, err := cache.copyContent(context.Background(), reportCacheTestToken("refused", content), func() ([]byte, error) { t.Fatal("budget refusal rendered a fallback"); return nil, nil }, 0, 1, false)
	reportCacheTestError(t, err, "EXPORT_DOWNLOAD_BUSY")
	close(release)
	for i := 0; i < 2; i++ {
		if err = <-errorsOut; err != nil {
			t.Fatal(err)
		}
	}
	if stats = cache.stats(); stats.inflight != 0 || stats.inflightBytes != 0 || stats.residentBytes > reportCacheResidentBytes {
		t.Fatal("flight reservations leaked", stats)
	}
}

func TestReportContentCacheConcurrentMissAndCancellation(t *testing.T) {
	cache := newReportContentCache()
	content := []byte("one immutable producer")
	token := reportCacheTestToken("singleflight", content)
	started, release := make(chan struct{}), make(chan struct{})
	var renders atomic.Int32
	render := func() ([]byte, error) {
		if renders.Add(1) == 1 {
			close(started)
		}
		<-release
		return bytes.Clone(content), nil
	}
	producer := make(chan error, 1)
	go func() { _, err := cache.copyContent(context.Background(), token, render, 0, 1, false); producer <- err }()
	<-started
	ctx, cancel := context.WithCancel(context.Background())
	cancelled := make(chan error, 1)
	go func() { _, err := cache.copyContent(ctx, token, render, 0, 1, false); cancelled <- err }()
	reportCacheTestUntil(t, func() bool { return cache.stats().waiters == 1 })
	cancel()
	if err := <-cancelled; !errors.Is(err, context.Canceled) {
		t.Fatal("waiter ignored cancellation", err)
	}
	results := make(chan error, 8)
	for i := 0; i < 8; i++ {
		go func() {
			part, err := cache.copyContent(context.Background(), token, render, 1, 5, false)
			if err == nil && !bytes.Equal(part, content[1:6]) {
				err = errors.New("singleflight returned wrong bytes")
			}
			results <- err
		}()
	}
	reportCacheTestUntil(t, func() bool { return cache.stats().waiters == 8 })
	close(release)
	if err := <-producer; err != nil {
		t.Fatal(err)
	}
	for i := 0; i < 8; i++ {
		if err := <-results; err != nil {
			t.Fatal(err)
		}
	}
	if renders.Load() != 1 || cache.stats().waiters != 0 {
		t.Fatal("concurrent miss did not singleflight only byte generation")
	}

	cancelCtx, cancelProducer := context.WithCancel(context.Background())
	cancelProducer()
	_, err := cache.copyContent(cancelCtx, reportCacheTestToken("cancel-before", content), render, 0, 1, false)
	if !errors.Is(err, context.Canceled) || renders.Load() != 1 {
		t.Fatal("cancelled request generated bytes", err)
	}
}

func TestReportContentCacheSameIDTokenMismatchFailsClosed(t *testing.T) {
	content := []byte("fixed export content")
	base := reportCacheTestToken("same-id", content)
	for name, change := range map[string]func(*reportContentToken){
		"snapshot": func(v *reportContentToken) { v.snapshotSHA = core.Digest([]byte("changed snapshot")) },
		"csv":      func(v *reportContentToken) { v.csvSHA = core.Digest([]byte("changed csv")) },
		"length":   func(v *reportContentToken) { v.length++ },
		"expiry":   func(v *reportContentToken) { v.expires = v.expires.Add(time.Second) },
	} {
		t.Run(name, func(t *testing.T) {
			cache := newReportContentCache()
			if _, err := cache.copyContent(context.Background(), base, func() ([]byte, error) { return bytes.Clone(content), nil }, 0, 1, false); err != nil {
				t.Fatal(err)
			}
			changed := base
			change(&changed)
			_, err := cache.copyContent(context.Background(), changed, func() ([]byte, error) { t.Fatal("metadata mismatch silently rendered replacement"); return nil, nil }, 0, 1, false)
			reportCacheTestError(t, err, "EXPORT_INTEGRITY_FAILED")
			if cache.stats().entries != 0 || cache.stats().residentBytes != 0 {
				t.Fatal("old bytes survived token mismatch")
			}
		})
	}
	cache := newReportContentCache()
	started, release := make(chan struct{}), make(chan struct{})
	result := make(chan error, 1)
	go func() {
		_, err := cache.copyContent(context.Background(), base, func() ([]byte, error) { close(started); <-release; return bytes.Clone(content), nil }, 0, 1, false)
		result <- err
	}()
	<-started
	changed := base
	changed.snapshotSHA = core.Digest([]byte("different"))
	reportCacheTestError(t, cache.observe(changed), "EXPORT_INTEGRITY_FAILED")
	close(release)
	reportCacheTestError(t, <-result, "EXPORT_INTEGRITY_FAILED")
	if cache.stats().entries != 0 || cache.stats().inflight != 0 {
		t.Fatal("invalidated producer published bytes")
	}
}

func TestReportContentCacheExpiryAndRenderErrors(t *testing.T) {
	content := []byte("fixed bounded bytes")
	for name, render := range map[string]func() ([]byte, error){
		"error":  func() ([]byte, error) { return nil, errors.New("synthetic render failure") },
		"hash":   func() ([]byte, error) { return []byte("changed fixed bytes"), nil },
		"length": func() ([]byte, error) { return []byte("short"), nil },
		"capacity": func() ([]byte, error) {
			b := make([]byte, len(content), reportCacheEntryBytes+1)
			copy(b, content)
			return b, nil
		},
	} {
		t.Run(name, func(t *testing.T) {
			cache := newReportContentCache()
			_, err := cache.copyContent(context.Background(), reportCacheTestToken(name, content), render, 0, 1, false)
			if err == nil || cache.stats().entries != 0 || cache.stats().inflightBytes != 0 {
				t.Fatal("invalid renderer result published or leaked reservation")
			}
		})
	}
	cache := newReportContentCache()
	now := time.Now().UTC()
	cache.now = func() time.Time { return now }
	token := reportCacheTestToken("expired", content)
	token.expires = now.Add(time.Second)
	_, err := cache.copyContent(context.Background(), token, func() ([]byte, error) { now = now.Add(2 * time.Second); return bytes.Clone(content), nil }, 0, 1, false)
	reportCacheTestError(t, err, "RESOURCE_NOT_FOUND")
	if cache.stats().entries != 0 {
		t.Fatal("expired generation published")
	}
	_, err = cache.copyContent(context.Background(), token, func() ([]byte, error) { t.Fatal("expired token rendered"); return nil, nil }, 0, 1, false)
	if err == nil {
		t.Fatal("expired token served")
	}
}

func TestReportContentCacheSnapshotValidationAndBoundedRenderer(t *testing.T) {
	snapshot := optimization175CSVGoldenSnapshot()
	raw, err := json.Marshal(snapshot)
	if err != nil {
		t.Fatal(err)
	}
	if _, err = decodeReportSnapshot(raw, core.Digest(raw)); err != nil {
		t.Fatal(err)
	}
	for name, mutate := range map[string]func(*reportSnapshot){"protocol": func(s *reportSnapshot) { s.Protocol = 2 }, "scope": func(s *reportSnapshot) { s.Report.Scope = "all_records" }} {
		t.Run(name, func(t *testing.T) {
			copy := snapshot
			mutate(&copy)
			bad, err := json.Marshal(copy)
			if err != nil {
				t.Fatal(err)
			}
			_, err = decodeReportSnapshot(bad, core.Digest(bad))
			reportCacheTestError(t, err, "EXPORT_INTEGRITY_FAILED")
		})
	}
	_, err = decodeReportSnapshot(append(raw, ' '), core.Digest(raw))
	reportCacheTestError(t, err, "EXPORT_INTEGRITY_FAILED")
	_, err = decodeReportSnapshot([]byte("{"), core.Digest([]byte("{")))
	reportCacheTestError(t, err, "EXPORT_INTEGRITY_FAILED")
	want := optimization175RequireCSVGolden(t)
	got, err := reportCSVWithLimit(snapshot, len(want))
	if err != nil || !bytes.Equal(got, want) || cap(got) != len(want) {
		t.Fatal("bounded renderer changed bytes or capacity", err)
	}
	if _, err = reportCSVWithLimit(snapshot, len(want)-1); err == nil {
		t.Fatal("bounded renderer overflow accepted")
	}
}

func TestReportContentCacheBoundedWaitAndCancelledProducer(t *testing.T) {
	cache := newReportContentCache()
	content := []byte("bounded wait bytes")
	token := reportCacheTestToken("bounded-wait", content)
	ctx, cancel := context.WithCancel(context.Background())
	started, release := make(chan struct{}), make(chan struct{})
	result := make(chan error, 1)
	go func() {
		_, err := cache.copyContent(ctx, token, func() ([]byte, error) { close(started); <-release; return bytes.Clone(content), nil }, 0, 1, false)
		result <- err
	}()
	<-started
	_, err := cache.copyContent(context.Background(), token, func() ([]byte, error) { t.Fatal("timed out waiter generated fallback"); return nil, nil }, 0, 1, false)
	reportCacheTestError(t, err, "EXPORT_DOWNLOAD_BUSY")
	cancel()
	close(release)
	if err = <-result; !errors.Is(err, context.Canceled) {
		t.Fatal("cancelled producer published", err)
	}
	if stats := cache.stats(); stats.entries != 0 || stats.waiters != 0 || stats.inflightBytes != 0 {
		t.Fatal("wait/cancel retained bytes or reservations", stats)
	}
}

func TestReportContentCacheServiceLazyLifetime(t *testing.T) {
	service := &Service{}
	var wg sync.WaitGroup
	results := make(chan *reportContentCache, 16)
	for i := 0; i < 16; i++ {
		wg.Add(1)
		go func() { defer wg.Done(); results <- service.reportContents() }()
	}
	wg.Wait()
	close(results)
	first := service.reportContents()
	for cache := range results {
		if cache != first {
			t.Fatal("direct Service did not use one lazy private cache")
		}
	}
	if (&Service{}).reportContents() == first {
		t.Fatal("cache shared across service/database lifetimes")
	}
}
