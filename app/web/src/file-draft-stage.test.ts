import { describe, it } from 'vitest';
import { fileDraftStageCases } from '../../packages/contracts/test/file-draft-stage-cases';
describe('read-only exact draft stages and recovery selection', () => { for (const [name, run] of fileDraftStageCases) it(name, run); });
