import test from 'node:test';
import { fileDraftStageCases } from '../../../packages/contracts/test/file-draft-stage-cases';
for (const [name, run] of fileDraftStageCases) test(name, run);
