import assert from 'node:assert/strict';
import { checkedInventory, inventoryURL, taskInventoryKinds, type InventoryItem, type WorkInventory } from '../src/work-inventory';
const id = (n: number) => '00000000-0000-4000-8000-' + String(n).padStart(12, '0');
export const taskInventoryItem = (patch: Partial<InventoryItem> = {}): InventoryItem => ({ id: id(2), project_id: id(1), title: '准确任务', version: 3, revision_id: null, related_id: null, state: 'in_progress', due_on: '2026-12-02', updated_at: '2026-12-01T00:00:00Z', ...patch });
export const taskInventoryFixture = (kind: typeof taskInventoryKinds[number]): WorkInventory => ({ kind, scope: 'my_readable_inventory', as_of: '2026-12-01T00:00:00Z', basis_sha256: 'a'.repeat(64), count: 1, next_cursor: null, items: [taskInventoryItem()] });
export const taskInventoryCases: ReadonlyArray<readonly [string, () => void]> = [
  ['all four task groups link to the existing exact Web project task entry and unchanged mobile detail', () => {
    assert.equal(taskInventoryKinds.length, 4);
    for (const kind of taskInventoryKinds) {
      const row = checkedInventory(taskInventoryFixture(kind), kind).items[0];
      assert.equal(inventoryURL(kind, row, 'web'), '/projects/' + id(1) + '?task=' + id(2));
      assert.equal(inventoryURL(kind, row, 'mobile'), '/pages/detail/index?kind=task&id=' + id(2));
    }
  }],
  ['task navigation rejects missing or injected project and task identities on both clients', () => {
    for (const kind of taskInventoryKinds) for (const client of ['web', 'mobile'] as const)
      for (const patch of [{ id: 'bad' }, { id: id(2) + '?project=other' }, { project_id: null }, { project_id: id(1) + '/other' }])
        assert.throws(() => inventoryURL(kind, taskInventoryItem(patch), client));
  }],
  ['task group changes and malformed rows cannot be mistaken for the authorized inventory', () => {
    const value = taskInventoryFixture('my_tasks');
    assert.throws(() => checkedInventory(value, 'participating_tasks'));
    for (const patch of [{ project_id: null }, { state: 'done' }, { related_id: id(4) }, { revision_id: id(5) }])
      assert.throws(() => checkedInventory({ ...value, items: [taskInventoryItem(patch)] }, 'my_tasks'));
  }],
];
