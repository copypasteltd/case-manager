import type { Me, Schemas } from './api';
type Content = Schemas['CostContent'];
const uuid = (v: unknown): v is string => typeof v === 'string' && /^[0-9a-f]{8}-[0-9a-f]{4}-[1-8][0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$/i.test(v);
// Decimal equality uses integer units, never Number conversion or rounding.
function amount(v: unknown): bigint | null { if (v === null) return null; if (typeof v !== 'string' || !/^(0|[1-9][0-9]{0,13})(\.[0-9]{1,6})?$/.test(v)) throw new Error('invalid amount'); const [whole, tail = ''] = v.split('.'); return BigInt(whole) * 1_000_000n + BigInt(tail.padEnd(6, '0')); }
export function costDraftReceipt(raw: unknown, content: Content, source: string, project: string | null, classification: string, me: Me, before?: Schemas['Cost']): raw is Schemas['Cost'] {
  try {
    if (!raw || typeof raw !== 'object' || Array.isArray(raw)) return false;
    const value = raw as Schemas['Cost'];
    return uuid(value.id) && (before ? value.id === before.id && value.version === before.version + 1 && value.creator_id === before.creator_id && value.current_revision_id !== before.current_revision_id : value.version === 1 && value.creator_id === me.user.id)
      && uuid(value.current_revision_id) && /^[a-f0-9]{64}$/.test(value.content_hash) && value.source_key === source.trim() && value.project_id === project && value.classification === classification
      && value.state === 'draft' && value.entry_kind === 'expense' && value.reversal_id === null && value.reverses_id === null
      && value.title === content.title.trim() && value.category === content.category.trim() && value.notes === content.notes && value.occurred_on === content.occurred_on && value.currency === content.currency && amount(value.amount) === amount(content.amount)
      && (value.counterparty?.party_id ?? null) === (content.counterparty?.party_id.toLowerCase() ?? null) && (value.counterparty?.revision_id ?? null) === (content.counterparty?.revision_id.toLowerCase() ?? null)
      && Array.isArray(value.allocations) && value.allocations.length === content.allocations.length && new Set(value.allocations.map(v => v.project_id)).size === value.allocations.length
      && value.allocations.every(v => content.allocations.some(c => v.project_id === (c.project_id?.toLowerCase() ?? null) && amount(v.amount) === amount(c.amount)))
      && Array.isArray(value.evidence_version_ids) && value.evidence_version_ids.length === content.evidence_version_ids.length && new Set(value.evidence_version_ids).size === value.evidence_version_ids.length && value.evidence_version_ids.every(v => content.evidence_version_ids.some(id => v === id.toLowerCase()));
  } catch { return false; }
}
