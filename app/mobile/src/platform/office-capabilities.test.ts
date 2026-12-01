import test from 'node:test';
import { officeCapabilitiesCases } from '../../../packages/contracts/test/office-capabilities-cases';
for (const [name, run] of officeCapabilitiesCases) test(name, run);
