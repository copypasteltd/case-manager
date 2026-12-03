import type { components } from './api';
import { runtimeCapabilities, runtimeReasons, type RuntimeCapabilityProjection, type RuntimeOptions } from './runtime-capabilities';

const nextSteps = Object.freeze({
  CHANNEL_MANAGED: Object.freeze(['请回到此会话对应的 TG 群话题，按该入口的当前权限发送请求。']),
  RUNTIME_UNAVAILABLE: Object.freeze(['请让管理员核对当前会话可选配置；安装台账、发布启用与服务在线情况须分别核实。']),
  CONTEXT_UNAVAILABLE: Object.freeze(['请核对当前共同阅读范围与 AI 处理许可，再重新读取当前会话配置。']),
  RUN_NOT_ALLOWED: Object.freeze(['请核对当前会话的运行权限；查阅权限不等于执行权限。']),
  CONVERSATION_READ_ONLY: Object.freeze(['请核对会话归档状态；需要恢复时由有权人员明确操作，再重新读取配置。']),
  unknown: Object.freeze(['请重新读取当前会话配置；仍无法确认时请管理员分别核对权限与运行条件。']),
  loading: Object.freeze(['请等待读取当前会话配置完成，再核对当前可选项。']),
  error: Object.freeze(['请重新读取当前会话配置；读取失败期间不要沿用先前的可选项。']),
  selectable: Object.freeze(['请核对当前可选配置与任务范围；选择和发送仍需本人明确操作及逐次权限核对。']),
});

/** Only current, validated selectable options may reach a composer; no installation or health inference. */
export function currentRuntimeOptions(value?: RuntimeOptions, error?: unknown, loading = false): {
  summary: RuntimeCapabilityProjection; options: RuntimeOptions | undefined; nextSteps: readonly string[];
} {
  try {
    const summary = runtimeCapabilities(value, error, loading);
    if (summary.availability === 'selectable' && value) {
      return { summary, nextSteps: nextSteps.selectable, options: { available: true, reason: null,
        profiles: value.profiles.map(p => ({
          id: p.id, skill_id: p.skill_id, skill_version: p.skill_version, skill_sha256: p.skill_sha256,
          runtime_version: p.runtime_version, configuration_sha256: p.configuration_sha256,
          max_input_tokens: p.max_input_tokens, max_output_tokens: p.max_output_tokens,
          max_tool_calls: p.max_tool_calls, timeout_seconds: p.timeout_seconds,
          ...(p.telegram_write_authorized === undefined ? {} : { telegram_write_authorized: p.telegram_write_authorized }),
        })),
      } };
    }
    const reason = summary.availability === 'unavailable' ? value?.reason : null;
    const knownReason = reason != null && Object.prototype.hasOwnProperty.call(runtimeReasons, reason);
    return { summary, options: undefined, nextSteps: error != null ? nextSteps.error : loading ? nextSteps.loading
      : knownReason ? nextSteps[reason as keyof typeof nextSteps] : nextSteps.unknown };
  } catch {
    return { summary: runtimeCapabilities(undefined, true), options: undefined, nextSteps: nextSteps.error };
  }
}

type Me = components['schemas']['Me'];
type Conversation = components['schemas']['Conversation'];
const uuid = /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i;
const timestamp = /^[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}(?:[.][0-9]{1,9})?(?:Z|[+-][0-9]{2}:[0-9]{2})$/;
const object = (v: unknown): v is Record<string, unknown> => !!v && typeof v === 'object' && !Array.isArray(v);
const positiveVersion = (v: unknown) => Number.isSafeInteger(v) && (v as number) >= 1;
const validID = (v: unknown) => typeof v === 'string' && uuid.test(v);

/** Public read identity only. Server/session controls decide expiry and authority, not this deterministic key. */
export function runtimeReadBasis(
  me: Pick<Me, 'user' | 'authorization_version' | 'session_expires_at'>,
  conversation: Pick<Conversation, 'id' | 'version' | 'current_revision_id' | 'context_security_version' | 'state' | 'type'>,
  epoch: number,
): string | undefined {
  try {
    if (!object(me) || !object(me.user) || !object(conversation)
      || !validID(me.user.id) || !validID(conversation.id) || !validID(conversation.current_revision_id)
      || !positiveVersion(me.authorization_version) || !positiveVersion(conversation.version) || !positiveVersion(conversation.context_security_version)
      || typeof me.session_expires_at !== 'string' || me.session_expires_at.length > 64
      || !timestamp.test(me.session_expires_at) || !Number.isFinite(Date.parse(me.session_expires_at))
      || !['active', 'archived'].includes(conversation.state) || !['private', 'project', 'telegram'].includes(conversation.type)
      || !Number.isSafeInteger(epoch) || epoch < 0) return undefined;
    return JSON.stringify([me.user.id, me.authorization_version, me.session_expires_at,
      conversation.id, conversation.version, conversation.current_revision_id, conversation.context_security_version,
      conversation.state, conversation.type, epoch]);
  } catch { return undefined; }
}
