import { createElement } from 'react';
import { renderToStaticMarkup } from 'react-dom/server';
import { describe, expect, it } from 'vitest';
import { coverageBasisFixture, coverageFileFixture, projectTemplateCoverageCases, projectTemplateCoverageFixture } from '../../packages/contracts/test/project-template-coverage-cases';
import { ProjectTemplateCoverage } from './ProjectTemplateCoverage';

describe('exact literal project template coverage on Web', () => { for (const [name, run] of projectTemplateCoverageCases) it(name, run); });
describe('compact read-only template coverage presentation', () => {
  it('shows exact revision content hash publication and per-file unknown checksums without bodies or commands', () => {
    const template = projectTemplateCoverageFixture(); template.schema.files = [coverageFileFixture({ content: '<script>never()</script>\nhttps://invalid.example/body\n{{project.name}}' })];
    const html = renderToStaticMarkup(createElement(ProjectTemplateCoverage, { template }));
    for (const text of [template.id, template.content_hash, '修订 3', '已发布', template.published_at!, 'unknown', '49152', '262144', 'Office', 'URL', '不插值', '公司制度', '签批']) expect(html).toContain(text);
    expect(html).toContain('scope="col"'); expect(html).toContain('scope="row"');
    expect(html).not.toMatch(/<(button|form|input|a|script|img|iframe)\b/); expect(html).not.toContain('never()'); expect(html).not.toContain('https://invalid.example/body'); expect(html).not.toContain('{{project.name}}');
  });
  it('renders safe no-template legacy unpublished archived mismatch and missing-initialization-basis states', () => {
    expect(renderToStaticMarkup(createElement(ProjectTemplateCoverage))).toContain('未选择项目模板');
    const legacy = projectTemplateCoverageFixture(); delete legacy.schema.files; expect(renderToStaticMarkup(createElement(ProjectTemplateCoverage, { template: legacy }))).toContain('旧修订未声明 files');
    for (const state of ['draft', 'archived'] as const) expect(renderToStaticMarkup(createElement(ProjectTemplateCoverage, { template: projectTemplateCoverageFixture({ state }) }))).toContain('仅供核对');
    const template = projectTemplateCoverageFixture(), mismatch = renderToStaticMarkup(createElement(ProjectTemplateCoverage, { template, context: 'plan', basis: { ...coverageBasisFixture(), published_revision: 4 } }));
    expect(mismatch).toContain('固定依据不匹配'); expect(mismatch).not.toContain('说明.md');
    const missing = renderToStaticMarkup(createElement(ProjectTemplateCoverage, { template, context: 'initialization' })); expect(missing).toContain('缺少准确模板依据'); expect(missing).not.toContain(template.id); expect(missing).not.toContain('说明.md');
  });
});
