import { describe, it } from 'node:test';
import { fileLifecycleEvidenceCases } from '../../../packages/contracts/test/file-lifecycle-evidence-cases';
describe('read-only exact file lifecycle evidence', () => {
  for (const [name, run] of fileLifecycleEvidenceCases) it(name, run);
});
