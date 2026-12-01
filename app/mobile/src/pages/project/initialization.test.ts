import { test } from 'node:test';
import { projectInitializationCases } from '../../../../packages/contracts/test/project-initialization-cases';
for (const [name, run] of projectInitializationCases) test('mobile project initialization: ' + name, run);
