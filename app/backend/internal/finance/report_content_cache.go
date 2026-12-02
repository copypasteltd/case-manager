package finance

import (
	"container/list"
	"context"
	"sync"
	"time"

	"copypaste.hk/platform/internal/core"
)

const reportCacheResidentBytes = 64 << 20
const reportCacheEntryBytes = 16 << 20
const reportCacheEntries = 8
const reportCacheInflight = 2
const reportCacheWaiters = 16
const reportCacheWait = 2 * time.Second
const reportCacheTTL = 5 * time.Minute

// The bounded renderer shares the original CSV rows/escaping. Its output
// buffer never grows beyond 16MiB, including capacity, on cache misses.
type reportCSVBuffer struct {
	content []byte
	limit   int
	ctx     context.Context
}

func (b *reportCSVBuffer) Write(p []byte) (int, error) {
	if b.ctx != nil {
		if err := b.ctx.Err(); err != nil {
			return 0, err
		}
	}
	if b.limit > 0 && len(p) > b.limit-len(b.content) {
		return 0, reportContentIntegrity()
	}
	n := len(b.content) + len(p)
	if n > cap(b.content) {
		capacity := max(4096, max(n, 2*cap(b.content)))
		if b.limit > 0 {
			capacity = min(capacity, b.limit)
		}
		next := make([]byte, len(b.content), capacity)
		copy(next, b.content)
		b.content = next
	}
	b.content = append(b.content, p...)
	return len(p), nil
}
func (b *reportCSVBuffer) WriteString(p string) (int, error) { return b.Write([]byte(p)) }
func (b *reportCSVBuffer) Bytes() []byte                     { return b.content }

// This is an immutable content identity, never a grant or a saved Actor/session.
// Only the current database loader constructs it for service requests.
type reportContentToken struct {
	orgID, exportID, snapshotSHA, csvSHA string
	length                               int64
	expires                              time.Time
}

type reportCacheEntry struct {
	token   reportContentToken
	content []byte
	until   time.Time
}
type reportCacheFlight struct {
	token reportContentToken
	done  chan struct{}
	err   error
}
type reportContentCache struct {
	mu                           sync.Mutex
	entries                      map[reportContentToken]*list.Element
	lru                          list.List
	flights                      map[reportContentToken]*reportCacheFlight
	residentBytes, inflightBytes int64
	waiters                      int
	hits, misses, renderCalls    uint64
	now                          func() time.Time
}

type reportCacheStats struct {
	residentBytes, inflightBytes int64
	entries, inflight, waiters   int
	hits, misses, renderCalls    uint64
}

func newReportContentCache() *reportContentCache {
	return &reportContentCache{entries: make(map[reportContentToken]*list.Element), flights: make(map[reportContentToken]*reportCacheFlight), now: time.Now}
}
func (s *Service) reportContents() *reportContentCache {
	s.reportCacheOnce.Do(func() { s.reportCache = newReportContentCache() })
	return s.reportCache
}
func reportContentIntegrity() error {
	return core.Fail(500, "EXPORT_INTEGRITY_FAILED", "报表内容校验失败，请重新生成")
}
func reportContentBusy() error {
	return core.Fail(429, "EXPORT_DOWNLOAD_BUSY", "报表内容生成繁忙，请稍后重试")
}
func (c *reportContentCache) remove(el *list.Element) {
	entry := el.Value.(*reportCacheEntry)
	delete(c.entries, entry.token)
	c.residentBytes -= int64(cap(entry.content))
	c.lru.Remove(el)
}
func (c *reportContentCache) prune(now time.Time) {
	for el := c.lru.Back(); el != nil; {
		previous := el.Prev()
		entry := el.Value.(*reportCacheEntry)
		if !now.Before(entry.until) || !now.Before(entry.token.expires) {
			c.remove(el)
		}
		el = previous
	}
}

// A different token for the same immutable export evicts old bytes and refuses
// this attempt. An in-flight old producer also loses its publish authority.
func (c *reportContentCache) mismatch(token reportContentToken) bool {
	changed := false
	for key, el := range c.entries {
		if key.orgID == token.orgID && key.exportID == token.exportID && key != token {
			c.remove(el)
			changed = true
		}
	}
	for key, flight := range c.flights {
		if key.orgID == token.orgID && key.exportID == token.exportID && key != token {
			flight.err = reportContentIntegrity()
			changed = true
		}
	}
	return changed
}
func (c *reportContentCache) evict(token reportContentToken) {
	c.mu.Lock()
	defer c.mu.Unlock()
	if el := c.entries[token]; el != nil {
		c.remove(el)
	}
}
func (c *reportContentCache) evictExport(orgID, exportID string) {
	c.mu.Lock()
	defer c.mu.Unlock()
	for key, el := range c.entries {
		if key.orgID == orgID && key.exportID == exportID {
			c.remove(el)
		}
	}
	for key, flight := range c.flights {
		if key.orgID == orgID && key.exportID == exportID {
			flight.err = reportContentIntegrity()
		}
	}
}
func (c *reportContentCache) observe(token reportContentToken) error {
	c.mu.Lock()
	defer c.mu.Unlock()
	c.prune(c.now())
	if c.mismatch(token) {
		return reportContentIntegrity()
	}
	return nil
}
func (c *reportContentCache) stats() reportCacheStats {
	c.mu.Lock()
	defer c.mu.Unlock()
	return reportCacheStats{c.residentBytes, c.inflightBytes, len(c.entries), len(c.flights), c.waiters, c.hits, c.misses, c.renderCalls}
}
func reportContentCopy(content []byte, offset, length int, full bool) ([]byte, error) {
	if full {
		return append([]byte(nil), content...), nil
	}
	if offset < 0 || length < 1 || length > 512<<10 {
		return nil, core.Invalid("range", "每段最多512KiB")
	}
	if offset >= len(content) {
		return nil, core.Fail(416, "EXPORT_RANGE_INVALID", "字节起点超出报表")
	}
	return append([]byte(nil), content[offset:min(offset+length, len(content))]...), nil
}

// copyContent never returns an alias into resident storage. Rendering and all
// database work happen outside mu. The generator transfers its private slice;
// callers receive only an independent full copy or <=512KiB range copy.
// At most 64MiB resident plus two <=16MiB generators are retained here. Decoded
// snapshots and response copies belong to the request, not this byte budget.
func (c *reportContentCache) copyContent(ctx context.Context, token reportContentToken, render func() ([]byte, error), offset, length int, full bool) ([]byte, error) {
	if err := ctx.Err(); err != nil {
		return nil, err
	}
	if token.length < 1 || token.length > reportCacheEntryBytes || token.orgID == "" || token.exportID == "" {
		return nil, reportContentIntegrity()
	}
	c.mu.Lock()
	now := c.now()
	c.prune(now)
	if !now.Before(token.expires) {
		c.mu.Unlock()
		return nil, core.Missing()
	}
	if c.mismatch(token) {
		c.mu.Unlock()
		return nil, reportContentIntegrity()
	}
	if el := c.entries[token]; el != nil {
		c.hits++
		c.lru.MoveToFront(el)
		out, err := reportContentCopy(el.Value.(*reportCacheEntry).content, offset, length, full)
		c.mu.Unlock()
		return out, err
	}
	if flight := c.flights[token]; flight != nil {
		if c.waiters >= reportCacheWaiters {
			c.mu.Unlock()
			return nil, reportContentBusy()
		}
		c.waiters++
		c.mu.Unlock()
		timer := time.NewTimer(reportCacheWait)
		defer timer.Stop()
		var err error
		select {
		case <-ctx.Done():
			err = ctx.Err()
		case <-timer.C:
			err = reportContentBusy()
		case <-flight.done:
		}
		c.mu.Lock()
		c.waiters--
		if err == nil {
			err = flight.err
		}
		if err == nil && !c.now().Before(token.expires) {
			err = core.Missing()
		}
		if err == nil {
			if el := c.entries[token]; el != nil {
				c.hits++
				c.lru.MoveToFront(el)
				out, copyErr := reportContentCopy(el.Value.(*reportCacheEntry).content, offset, length, full)
				c.mu.Unlock()
				return out, copyErr
			}
			err = reportContentBusy()
		}
		c.mu.Unlock()
		return nil, err
	}
	// No unbounded queue and no bypass/fallback renderer on budget refusal.
	if len(c.flights) >= reportCacheInflight || c.inflightBytes+reportCacheEntryBytes > reportCacheInflight*reportCacheEntryBytes {
		c.mu.Unlock()
		return nil, reportContentBusy()
	}
	flight := &reportCacheFlight{token: token, done: make(chan struct{})}
	c.flights[token] = flight
	c.inflightBytes += reportCacheEntryBytes
	c.misses++
	c.renderCalls++
	c.mu.Unlock()

	content, err := render()
	if err == nil {
		err = ctx.Err()
	}
	if err == nil && (int64(len(content)) != token.length || len(content) > reportCacheEntryBytes || cap(content) > reportCacheEntryBytes || core.Digest(content) != token.csvSHA) {
		err = reportContentIntegrity()
	}
	c.mu.Lock()
	defer c.mu.Unlock()
	if flight.err != nil {
		err = flight.err
	}
	if err == nil && !c.now().Before(token.expires) {
		err = core.Missing()
	}
	if err == nil {
		for len(c.entries) >= reportCacheEntries || c.residentBytes+int64(cap(content)) > reportCacheResidentBytes {
			c.remove(c.lru.Back())
		}
		until := c.now().Add(reportCacheTTL)
		if token.expires.Before(until) {
			until = token.expires
		}
		c.entries[token] = c.lru.PushFront(&reportCacheEntry{token: token, content: content, until: until})
		c.residentBytes += int64(cap(content))
	}
	delete(c.flights, token)
	c.inflightBytes -= reportCacheEntryBytes
	flight.err = err
	close(flight.done)
	if err != nil {
		return nil, err
	}
	return reportContentCopy(content, offset, length, full)
}
