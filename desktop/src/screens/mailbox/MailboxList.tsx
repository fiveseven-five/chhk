import type { MailItem, VerifyState } from '../../lib/types'

/**
 * MailboxList: the content-addressed mail list.
 * Sorted newest-first, unread mail bold, per-item verify badge,
 * digest shown as the short content address.
 */
function verifyState(item: MailItem): VerifyState {
  if (item.expired) return "expired"
  if (item.verified === true) return "verified"
  if (item.verified === false) return "rejected"
  return "unverified"
}

const BADGE: Record<VerifyState, string> = {
  verified: "✓ verified",
  rejected: "✗ rejected",
  unverified: "… unverified",
  expired: "⌛ expired",
}

interface Props {
  items: MailItem[]
  unread: Set<string>
  onOpen?: (digest: string) => void
}

export default function MailboxList({ items, unread, onOpen }: Props) {
  const sorted = [...items].sort(
    (a, b) => Date.parse(b.received_at) - Date.parse(a.received_at),
  )
  return (
    <ul className="mailbox-list" aria-label="mailbox">
      {sorted.map((item) => {
        const isUnread = unread.has(item.digest)
        return (
          <li key={item.digest} data-digest={item.digest} className={isUnread ? "unread" : ""}>
            <button onClick={() => onOpen?.(item.digest)}>
              <span className="from">{item.from_key_id.slice(0, 16)}</span>
              <span className="date">{item.received_at}</span>
              <span className={`verify ${verifyState(item)}`}>{BADGE[verifyState(item)]}</span>
              {item.flags !== "0x00" && <span className="flags">{item.flags}</span>}
              <span className="digest">{item.digest.slice(0, 12)}</span>
              <span className="preview">{item.payload.slice(0, 80)}</span>
            </button>
          </li>
        )
      })}
    </ul>
  )
}
