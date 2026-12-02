export type StatusTarget = 'h5' | 'mini' | 'rn';
export type StatusKind = 'status' | 'alert';
type LiveRegion = 'none' | 'polite' | 'assertive';
export type StatusSemantics = {
  role?: StatusKind; 'aria-live'?: 'polite' | 'assertive'; 'aria-atomic'?: true;
  ariaRole?: StatusKind; accessibilityRole?: 'alert'; accessibilityLiveRegion?: LiveRegion;
};

// Presentation only: unsupported targets get the visible label, not guessed ARIA.
export function statusSemantics(target: StatusTarget, kind: StatusKind): StatusSemantics {
  if (kind !== 'status' && kind !== 'alert') return {};
  const live = kind === 'alert' ? 'assertive' : 'polite';
  if (target === 'h5') return { role: kind, 'aria-live': live, 'aria-atomic': true };
  if (target === 'mini') return { ariaRole: kind };
  if (target === 'rn') return kind === 'alert' ? { accessibilityRole: 'alert', accessibilityLiveRegion: live } : { accessibilityLiveRegion: live };
  return {};
}

// Translate only the two reviewed feedback roles; never cast arbitrary mini roles
// to AccessibilityRole. Existing explicit RN role/live-region props win.
export function nativeStatusSemantics<Role extends string>(props: { ariaRole?: string; accessibilityRole?: Role; accessibilityLiveRegion?: LiveRegion }) {
  const role = props.accessibilityRole ?? props.ariaRole;
  const mapped: StatusSemantics = role === 'status' || role === 'alert' ? statusSemantics('rn', role) : {};
  return {
    ...(mapped.accessibilityRole ? { accessibilityRole: mapped.accessibilityRole } : {}),
    ...(mapped.accessibilityLiveRegion ? { accessibilityLiveRegion: mapped.accessibilityLiveRegion } : {}),
    ...(props.accessibilityRole !== undefined && props.accessibilityRole !== 'status' ? { accessibilityRole: props.accessibilityRole } : {}),
    ...(props.accessibilityLiveRegion !== undefined ? { accessibilityLiveRegion: props.accessibilityLiveRegion } : {}),
  };
}
