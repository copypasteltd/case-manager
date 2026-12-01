import type { components } from './api';

export type RuntimeOptions = components['schemas']['RuntimeOptions'];
export const runtimeReasons = {
  CHANNEL_MANAGED: '此会话由TG入口管理，请从指定群话题发送新的请求。',
  RUNTIME_UNAVAILABLE: '当前接口未提供可选执行配置；不能据此判断安装、启用或服务在线状态。',
  CONTEXT_UNAVAILABLE: '共同阅读范围或 AI 处理许可尚未通过当前核对。',
  RUN_NOT_ALLOWED: '当前权限只允许查阅会话。',
  CONVERSATION_READ_ONLY: '会话已归档，请先恢复再发送。',
} as const;
export function runtimeReasonText(reason: string | null): string {
  return reason && Object.prototype.hasOwnProperty.call(runtimeReasons, reason)
    ? runtimeReasons[reason as keyof typeof runtimeReasons]
    : '当前可用性原因尚未识别，请重新读取当前会话配置；不据此推断服务状态。';
}
export type RuntimeCapabilityProjection = {
  availability: 'selectable' | 'unavailable' | 'unknown';
  message: string;
  layers: ReadonlyArray<{ label: string; text: string }>;
  profileIDs: readonly string[];
};
const uuid = /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i;
const sha = /^[0-9a-f]{64}$/;
const token = /^[A-Za-z0-9][A-Za-z0-9._+-]{0,99}$/;
function object(v: unknown): v is Record<string, unknown> { return !!v && typeof v === 'object' && !Array.isArray(v); }
function profile(v: unknown): boolean {
  return object(v) && typeof v.id === 'string' && uuid.test(v.id)
    && ['skill_id', 'skill_version', 'runtime_version'].every(k => typeof v[k] === 'string' && token.test(v[k] as string))
    && ['skill_sha256', 'configuration_sha256'].every(k => typeof v[k] === 'string' && sha.test(v[k] as string))
    && ['max_input_tokens', 'max_output_tokens', 'max_tool_calls', 'timeout_seconds'].every(k => Number.isSafeInteger(v[k]) && (v[k] as number) > 0)
    && (v.telegram_write_authorized === undefined || typeof v.telegram_write_authorized === 'boolean');
}
/** A read projection, not runtime admission, installation discovery or health probing. */
export function runtimeCapabilities(value?: RuntimeOptions, error?: unknown, loading = false): RuntimeCapabilityProjection {
  let availability: RuntimeCapabilityProjection['availability'] = 'unknown';
  let message = '尚未取得当前会话可选配置，未知。';
  let profileIDs: string[] = [];
  const v: unknown = value;
  if (error != null) message = '当前配置读取失败，可用性未知；不展示旧的可选配置。';
  else if (loading) message = '正在读取当前会话配置，可用性尚未核对。';
  else if (v !== undefined) {
    if (!object(v) || typeof v.available !== 'boolean' || !(v.reason === null || typeof v.reason === 'string')
      || !Array.isArray(v.profiles) || !v.profiles.every(profile)
      || new Set(v.profiles.map(p => (p as { id: string }).id)).size !== v.profiles.length
      || (v.available ? v.profiles.length === 0 || v.reason !== null : v.profiles.length !== 0)) {
      message = '返回的可选配置信息不完整或不一致，可用性未知。';
    } else if (v.available) {
      availability = 'selectable';
      profileIDs = v.profiles.map(p => (p as { id: string }).id);
      message = '当前接口返回 ' + profileIDs.length + ' 项可选配置；实际执行仍须逐次核对权限与运行条件。';
    } else {
      availability = 'unavailable';
      message = runtimeReasonText(v.reason as string | null);
    }
  }
  return { availability, message, profileIDs, layers: [
    { label: '源码支持', text: '源码包含八类秘书任务的受控入口；源码支持不代表实际安装或正式验收。' },
    { label: '候选与完整目录', text: '未知：当前接口未返回候选或完整Skill目录。' },
    { label: '安装与发布启用', text: '未知：当前接口不提供完整安装台账或发布启用证明；可选配置不能替代它们。' },
    { label: '当前会话', text: message },
    { label: 'Provider与broker在线', text: '未知：当前接口未返回Provider或broker健康证据。' },
  ] };
}
