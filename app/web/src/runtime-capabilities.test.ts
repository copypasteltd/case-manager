import { describe, it } from 'vitest';
import { runtimeCapabilitiesCases } from '../../packages/contracts/test/runtime-capabilities-cases';
describe('current runtime capability evidence', () => { for (const [name, run] of runtimeCapabilitiesCases) it(name, run); });
