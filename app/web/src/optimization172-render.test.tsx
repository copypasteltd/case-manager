import { describe, expect, it } from 'vitest';
import { renderToStaticMarkup } from 'react-dom/server';
import { RuntimeCapabilitySummary } from './RuntimeCapabilitySummary';
import { RunEvidenceSummary } from './RunEvidenceSummary';
import { runtimeOptionsFixture } from '../../packages/contracts/test/runtime-capabilities-cases';
import { runEvidenceFixture } from '../../packages/contracts/test/run-evidence-cases';

describe('read-only capability and execution evidence rendering', () => {
  it('renders unknown external layers and current options without selecting or starting work', () => {
    const html = renderToStaticMarkup(<RuntimeCapabilitySummary value={runtimeOptionsFixture()} />);
    expect(html).toContain('当前接口返回'); expect(html).toContain('未知'); expect(html).toContain('不代表');
    expect(html).not.toContain('<form'); expect(html).not.toContain('<button');
    expect(html.match(/role="status"/g)).toHaveLength(1);
  });
  it('hides old options during loading or read errors and never emits the private error', () => {
    for (const props of [{ loading: true }, { error: new Error('synthetic-private-error') }]) {
      const html = renderToStaticMarkup(<RuntimeCapabilitySummary value={runtimeOptionsFixture()} {...props} />);
      expect(html).not.toContain('00000000-0000-4000-8000-000000000001');
      expect(html).not.toContain('synthetic-private-error');
    }
  });
  it('shows run completion as a report rather than adoption, delivery or independent acceptance', () => {
    const html = renderToStaticMarkup(<RunEvidenceSummary run={runEvidenceFixture()} />);
    expect(html).toContain('不代表整项业务完成'); expect(html).toContain('未知');
    expect(html).not.toContain('href='); expect(html).not.toContain('<form');
    expect(html).not.toContain('role="status"');
  });
});
