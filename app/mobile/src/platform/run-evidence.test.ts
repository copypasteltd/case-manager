import test from 'node:test';
import { runEvidenceCases } from '../../../packages/contracts/test/run-evidence-cases';
for (const [name, run] of runEvidenceCases) test(name, run);
