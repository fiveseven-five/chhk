import { useState } from 'react'
import type { MailItem } from '../../lib/types'

/**
 * MailboxReadView: the full-mail reading pane. Shows the sender key
 * id, the verify state, the raw flags, the digest (content address),
 * and the payload body. Expiry is surfaced as a banner, never hidden.
 */
interface Props {
  item: MailItem | null
  onClose?: () => void
}

const BADGE: Record<string, string> = {
  "0x00": "plain mail",
  "0x04": "voice mail",
  "0x08": "SHOW (device display)",
  "0x0c": "SHOW+VOICE",
}

export default function MailboxReadView({ item, onClose }: Props) {
  const [showRaw, setShowRaw] = useState(false)
  if (!item) {
    return <p className="empty">select a message</p>
  }
  return (
    <article className="read-view" aria-label="reading pane">
      {item.expired && <p className="expired-banner">this mail expired — verify will fail</p>}
      <header>
        <span className="from">{item.from_key_id.slice(0, 16)}</span>
        <span className="date">{item.received_at}</span>
        <span className={`badge ${item.verified === true ? "verified" : item.verified === false ? "rejected" : "unverified"}`}>
          {item.verified === true ? "✓ verified" : item.verified === false ? "✗ rejected" : "… unverified"}
        </span>
        <span className="flags" title={BADGE[item.flags] ?? item.flags}>{item.flags}</span>
      </header>
      <p className="digest">
        <label>digest</label>
        <code>{item.digest}</code>
      </p>
      <div className="body">{item.payload}</div>
      <details>
        <summary>technical</summary>
        <pre>{showRaw ? JSON.stringify(item, null, 2) : "show raw"}</pre>
        <button onClick={() => setShowRaw((v) => !v)}>{showRaw ? "hide raw" : "show raw"}</button>
      </details>
      <button onClick={onClose}>close</button>
    </article>
  )
}
