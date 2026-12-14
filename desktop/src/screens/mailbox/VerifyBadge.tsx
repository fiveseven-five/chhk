import type { VerifyState } from '../../lib/types'

/**
 * VerifyBadge: the single verification-state badge used in the mail
 * rows and the reading pane. One component, four states, colored by
 * trust semantics (green verified, red rejected, gray unverified,
 * amber expired).
 */
const LABELS: Record<VerifyState, string> = {
  verified: "✓ verified",
  rejected: "✗ rejected",
  unverified: "… unverified",
  expired: "⌛ expired",
}

export default function VerifyBadge({ state }: { state: VerifyState }) {
  return (
    <span className={`verify-badge ${state}`} role="status" aria-label={`mail is ${state}`}>
      {LABELS[state]}
    </span>
  )
}
