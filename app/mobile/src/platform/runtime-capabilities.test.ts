import test from 'node:test';
import { runtimeCapabilitiesCases } from '../../../packages/contracts/test/runtime-capabilities-cases';
for (const [name, run] of runtimeCapabilitiesCases) test(name, run);
