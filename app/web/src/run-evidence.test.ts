import { describe, it } from 'vitest';
import { runEvidenceCases } from '../../packages/contracts/test/run-evidence-cases';
describe('current exact run evidence', () => { for (const [name, run] of runEvidenceCases) it(name, run); });
