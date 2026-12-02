import { exportStates, type ReportExport } from './finance-reports';

export type ReportExportTone = 'neutral' | 'info' | 'warning' | 'danger' | 'muted';
type ReportExportPresentation = Readonly<{ label: string; tone: ReportExportTone; description: string }>;

const presentations = Object.freeze({
  queued: Object.freeze({
    label: exportStates.queued, tone: 'neutral',
    description: '导出任务等待生成，尚未生成文件。',
  }),
  running: Object.freeze({
    label: exportStates.running, tone: 'info',
    description: '正在生成导出文件，请等待当前任务结果。',
  }),
  retry_wait: Object.freeze({
    label: exportStates.retry_wait, tone: 'warning',
    description: '导出任务等待后台重试，尚未生成文件。',
  }),
  succeeded: Object.freeze({
    label: exportStates.succeeded, tone: 'info',
    description: '文件已生成；不代表业务审核通过，下载仍取决于当前权限与有效期。',
  }),
  dead: Object.freeze({
    label: exportStates.dead, tone: 'danger',
    description: '文件生成失败；请重新读取当前任务核对状态。',
  }),
  cancelled: Object.freeze({
    label: exportStates.cancelled, tone: 'muted',
    description: '导出任务已取消；取消不代表删除业务资料，也不授予下载权限。',
  }),
  expired: Object.freeze({
    label: exportStates.expired, tone: 'muted',
    description: '导出任务已过有效期，不能再下载；请重新核对当前任务。',
  }),
} satisfies Record<ReportExport['state'], ReportExportPresentation>);

const unknownPresentation: ReportExportPresentation = Object.freeze({
  label: '状态待核对', tone: 'muted',
  description: '请重新读取当前任务；状态说明不授予下载或取消权限。',
});

/** Display only: current download/cancel authority remains on the original response. */
export function reportExportPresentation(state: unknown): ReportExportPresentation {
  return typeof state === 'string' && Object.prototype.hasOwnProperty.call(presentations, state)
    ? presentations[state as ReportExport['state']]
    : unknownPresentation;
}
