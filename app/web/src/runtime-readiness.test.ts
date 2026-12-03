import { describe, it } from 'vitest';
import { runtimeReadinessCases } from '../../packages/contracts/test/runtime-readiness-cases';
describe('current runtime readiness and exact read basis', () => { for (const [name, run] of runtimeReadinessCases) it(name, run); });
