import { describe, expect, it } from 'vitest';
import type { Me, Schemas } from './api';
import { costDraftReceipt } from './finance-cost-receipt';
const id = (n: number) => '00000000-0000-4000-8000-' + String(n).padStart(12, '0');
const me = { user: { id: id(1) } } as Me;
const content: Schemas['CostContent'] = { title: '  Actual draft  ', occurred_on: null, currency: 'HKD', amount: '45035996273704.95', category: ' service ', counterparty: { party_id: id(2), revision_id: id(3) }, allocations: [{ project_id: id(4), amount: '45035996273704.95' }], evidence_version_ids: [id(6), id(5)], notes: 'Actual notes, not persisted in intent metadata' };
const receipt = (): Schemas['Cost'] => ({ ...content, title: 'Actual draft', category: 'service', id: id(7), version: 1, creator_id: me.user.id, source_key: 'manual:fixed-source', current_revision_id: id(8), content_hash: 'a'.repeat(64), project_id: id(4), classification: 'project_restricted', state: 'draft', entry_kind: 'expense', reversal_id: null, reverses_id: null, evidence_version_ids: [id(5), id(6)] } as Schemas['Cost']);
const accepted = (raw: unknown, before?: Schemas['Cost']) => costDraftReceipt(raw, content, 'manual:fixed-source', id(4), 'project_restricted', me, before);
describe('ordinary draft receipt exactness before financial intent confirmation', () => {
  it('accepts normalized strings, reordered exact evidence and decimal units without lossy numeric conversion', () => {
    expect(accepted(receipt())).toBe(true); expect(accepted({ ...receipt(), amount: content.amount + '0', allocations: [{ project_id: id(4), amount: content.amount + '0' }] })).toBe(true);
  });
  it('rejects wrong source, actor, scope, fact, state or version rather than claiming confirmation', () => {
    for (const patch of [{ source_key: 'manual:other' }, { project_id: null }, { creator_id: id(9) }, { version: 2 }, { state: 'confirmed' }, { content_hash: 'bad' }, { current_revision_id: 'bad' }, { amount: '45035996273704.94' }, { counterparty: null }, { notes: 'changed' }, { evidence_version_ids: [id(5), id(5)] }, { allocations: [{ project_id: id(4), amount: '1' }] }]) expect(accepted({ ...receipt(), ...patch })).toBe(false);
  });
  it('binds edits to the exact original cost and next revision while retaining its original creator', () => {
    const before = { ...receipt(), version: 8, current_revision_id: id(9), creator_id: id(10) }, updated = { ...receipt(), version: 9, creator_id: id(10) };
    expect(accepted(updated, before)).toBe(true);
    for (const patch of [{ id: id(11) }, { version: 8 }, { creator_id: me.user.id }, { current_revision_id: before.current_revision_id }]) expect(accepted({ ...updated, ...patch }, before)).toBe(false);
  });
  it('accepts deliberately incomplete draft facts but never invents amounts or date facts', () => {
    const draft = { ...content, occurred_on: null, currency: null, amount: null, counterparty: null, allocations: [], evidence_version_ids: [] };
    expect(costDraftReceipt({ ...receipt(), ...draft, title: draft.title.trim(), category: draft.category.trim() }, draft, 'manual:fixed-source', id(4), 'project_restricted', me)).toBe(true);
    expect(accepted(null)).toBe(false); expect(accepted({ ...receipt(), amount: 'NaN' })).toBe(false);
  });
});
