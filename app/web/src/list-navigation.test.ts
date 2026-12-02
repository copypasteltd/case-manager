import { describe, expect, it } from 'vitest';
import { listNavigationCases } from '../../packages/contracts/test/list-navigation-cases';
import { listPath, readListState } from './list-navigation';

describe('Web shared174 finite navigation contract', () => {
  for (const [name, check] of listNavigationCases) it(name, check);
  it('projects and requests canonical URLs contain only admitted state, not q or arbitrary return', () => {
    for (const kind of ['projects', 'requests'] as const) {
      expect(listPath(kind, readListState(kind, '?state=draft'))).toBe('/' + kind + '?state=draft');
      for (const search of ['?state=draft&state=draft', '?state=draft&q=private', '?return=https://outside.invalid', '?state=draft&unknown=x', '?state=' + 'x'.repeat(513)]) {
        expect(listPath(kind, readListState(kind, search))).toBe('/' + kind);
      }
    }
  });
  it('POP and forward decode the actual URL rather than a stale control value', () => {
    const history = ['?state=draft', '?state=active', '?state=archived'];
    expect([2, 1, 0, 1, 2].map(index => readListState('projects', history[index]))).toEqual(['archived', 'active', 'draft', 'active', 'archived']);
    expect(readListState('requests', '?state=approved')).toBe('approved');
    expect(readListState('requests', '?state=active')).toBe('');
  });
});
