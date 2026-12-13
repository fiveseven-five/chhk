import { useState } from 'react'
import type { Draft } from '../../lib/types'

/**
 * ComposeDraft: write a message, set the recipient key hash and TTL,
 * seal (the MCP seal path), then send to a relay.
 */
interface Props {
  onSeal?: (draft: Draft) => Promise<Draft["sealed"]>
  onSend?: (envelopeHex: string, relayHost: string, relayPort: number) => Promise<void>
}

export default function ComposeDraft({ onSeal, onSend }: Props) {
  const [body, setBody] = useState("")
  const [recipient, setRecipient] = useState("")
  const [ttl, setTtl] = useState(72)
  const [relayHost, setRelayHost] = useState("127.0.0.1")
  const [relayPort, setRelayPort] = useState(9000)
  const [sealed, setSealed] = useState<Draft["sealed"]>()
  const [error, setError] = useState<string | null>(null)
  const [sending, setSending] = useState(false)

  async function seal() {
    setError(null)
    try {
      const s = await onSeal?.({
        id: crypto.randomUUID(),
        body,
        recipient_key_hash: recipient,
        ttl_hours: ttl,
        created_at: new Date().toISOString(),
      })
      setSealed(s)
    } catch (e) {
      setError(String(e))
    }
  }

  async function send() {
    if (!sealed) return
    setSending(true)
    try {
      await onSend?.(sealed.envelope, relayHost, relayPort)
    } catch (e) {
      setError(String(e))
    } finally {
      setSending(false)
    }
  }

  return (
    <section className="compose" aria-label="compose">
      <textarea
        value={body}
        onChange={(e) => setBody(e.target.value)}
        placeholder="message"
        rows={6}
      />
      <input
        value={recipient}
        onChange={(e) => setRecipient(e.target.value)}
        placeholder="recipient key hash (64 hex)"
      />
      <label>
        ttl hours
        <input
          type="number"
          min={1}
          max={8760}
          value={ttl}
          onChange={(e) => setTtl(Number(e.target.value))}
        />
      </label>
      <button disabled={!body || recipient.length !== 64} onClick={seal}>
        seal
      </button>
      {sealed && (
        <div className="sealed">
          <code>{sealed.envelope.slice(0, 32)}…</code>
          <input value={relayHost} onChange={(e) => setRelayHost(e.target.value)} />
          <input
            type="number"
            value={relayPort}
            onChange={(e) => setRelayPort(Number(e.target.value))}
          />
          <button disabled={sending} onClick={send}>
            {sending ? "sending…" : "send to relay"}
          </button>
        </div>
      )}
      {error && <p className="error">{error}</p>}
    </section>
  )
}
