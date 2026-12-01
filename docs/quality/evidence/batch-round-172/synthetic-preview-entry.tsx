import React, { useState } from 'react';
import { createRoot } from 'react-dom/client';
import { RuntimeCapabilitySummary } from '../../web/src/RuntimeCapabilitySummary';
import { RunEvidenceSummary } from '../../web/src/RunEvidenceSummary';
import { FileDraftStage } from '../../web/src/FileDraftStage';
import { ProjectTemplateCoverage } from '../../web/src/ProjectTemplateCoverage';
import '@copypaste/design/tokens.css';
import '../../web/src/styles.css';
const id = (n: number) => '00000000-0000-4000-8000-' + String(n).padStart(12, '0');
const options = { available: true, reason: null, profiles: [{ id: id(1), skill_id: 'file-update', skill_version: '1.7.0', skill_sha256: 'a'.repeat(64), runtime_version: 'codex-sdk-0.164.0', configuration_sha256: 'b'.repeat(64), max_input_tokens: 1000, max_output_tokens: 500, max_tool_calls: 10, timeout_seconds: 60 }] };
const run = { id: id(2), conversation_id: id(3), actor_id: id(4), version: 2, last_event_seq: 2, state: 'succeeded', outcome: 'completed', profile_id: id(1), client_message_id: id(5), can_cancel: false, result_refs: [] };
function Gallery() { const [unknown, setUnknown] = useState(false); return <main style={{maxWidth:1060,margin:'32px auto',padding:24}}><header className='panel'><h1>172 只读证据说明</h1><p>合成数据组件展示 · 不是生产业务记录或正式验收</p><p>无模型调用、无生产写入、无身份配置；演示当前接口返回与未知事实的区别。</p><button className='button secondary' onClick={() => setUnknown(v => !v)}>{unknown ? '恢复合成可选配置' : '模拟配置读取失败'}</button></header><section className='panel'><RuntimeCapabilitySummary value={options} error={unknown ? new Error('synthetic-only') : undefined}/></section><section className='panel'><RunEvidenceSummary run={run as any}/></section><section className='panel'><FileDraftStage/></section><section className='panel'><ProjectTemplateCoverage/><p>本例没有模板，不推断旧项目依据或公司政策采纳。</p></section></main>; }
createRoot(document.getElementById('root')!).render(<Gallery/>);
