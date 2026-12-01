import { describe, it } from 'vitest';
import { taskInventoryCases } from '../../packages/contracts/test/task-inventory-cases';
describe('exact task inventory routes across clients', () => { for (const [name, run] of taskInventoryCases) it(name, run); });
