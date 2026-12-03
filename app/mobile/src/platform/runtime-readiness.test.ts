import test from 'node:test';
import { runtimeReadinessCases } from '../../../packages/contracts/test/runtime-readiness-cases';
for (const [name, run] of runtimeReadinessCases) test(name, run);
