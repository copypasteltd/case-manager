import test from 'node:test';
import { projectTemplateCoverageCases } from '../../../packages/contracts/test/project-template-coverage-cases';

for (const [name, run] of projectTemplateCoverageCases) test('mobile template coverage: ' + name, run);
