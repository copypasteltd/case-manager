import test from 'node:test';
import { listNavigationCases } from '../../../packages/contracts/test/list-navigation-cases';
for (const [name, run] of listNavigationCases) test('mobile/shared list navigation: ' + name, run);
