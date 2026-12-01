import test from 'node:test';
import { taskInventoryCases } from '../../../../packages/contracts/test/task-inventory-cases';
for (const [name, run] of taskInventoryCases) test('mobile task inventory links: ' + name, run);
