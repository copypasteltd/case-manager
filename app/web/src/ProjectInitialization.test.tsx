import { describe, expect, it } from 'vitest';
import { renderToStaticMarkup } from 'react-dom/server';
import { MemoryRouter } from 'react-router-dom';
import { projectInitializationCases, initializationFixture, templateFileFixture } from '../../packages/contracts/test/project-initialization-cases';
import { ProjectInitializationItems } from './ProjectInitialization';
import { ProjectTemplateFiles, ProjectTemplateFileEditor } from './ProjectTemplatesFiles';

describe('bounded project initialization contract on Web', () => { for (const [name, run] of projectInitializationCases) it(name, run); });
describe('project initialization presentation', () => {
  it('renders literal template source without executing HTML or remote image loads', () => {
    const file = templateFileFixture({ content: '<script>bad()</script>\n<img src=https://invalid.example/pixel>\n{{project.name}}' });
    const html = renderToStaticMarkup(<ProjectTemplateFiles files={[file]} />);
    expect(html).not.toMatch(/<(script|img|iframe)\b/); expect(html).toContain('&lt;script&gt;'); expect(html).toContain('{{project.name}}'); expect(html).toContain('不替换');
  });
  it('links only completed exact versions and visibly distinguishes initialization failures', () => {
    const value = initializationFixture(); value.items[1].state = 'needs_reauthorization'; value.items[1].error_code = 'AUTHORIZATION_CHANGED';
    const html = renderToStaticMarkup(<MemoryRouter><ProjectInitializationItems value={value} /></MemoryRouter>);
    expect(html).toContain('/files/' + value.items[0].file_id + '?version=' + value.items[0].file_version_id); expect((html.match(/href=/g) ?? []).length).toBe(1); expect(html).toContain('需要本人重新授权'); expect(html).not.toContain('upload_id');
  });
  it('keeps file editor controls labelled and preserves an invalid removed folder for review', () => {
    const html = renderToStaticMarkup(<ProjectTemplateFileEditor files={[templateFileFixture({ folder: '已移除目录' })]} folders={[]} issues={[{ path: 'files.0.folder', message: '请重新选择目录' }]} onChange={() => {}} />);
    expect(html).toContain('for="template-file-0-folder"'); expect(html).toContain('aria-invalid="true"'); expect(html).toContain('已移除，请重选'); expect(html).toContain('请重新选择目录'); expect(html).toContain('256 KiB');
  });
  it('keeps legacy empty manifests explicit rather than claiming generated file success', () => {
    const value = { ...initializationFixture(), state: 'complete' as const, items: [], can_retry: false };
    const html = renderToStaticMarkup(<ProjectInitializationItems value={value} />); expect(html).toContain('不'); expect(html).toContain('不会补造'); expect(html).not.toContain('href=');
  });
});
