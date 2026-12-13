import type { Relay } from '../../lib/types'

/**
 * RelayList: the relay nodes the desktop talks to, with reachability
 * and the self-reported status (pending/drops/peers).
 */
interface Props {
  relays: Relay[]
  onCheck?: (relay: Relay) => void
}

export default function RelayList({ relays, onCheck }: Props) {
  return (
    <ul className="relay-list" aria-label="relays">
      {relays.map((r) => (
        <li key={`${r.host}:${r.port}`} className={r.reachable ? "up" : "down"}>
          <span className="addr">
            {r.host}:{r.port}
          </span>
          <span className="state">{r.reachable ? "● up" : "○ down"}</span>
          {r.status && (
            <span className="status">
              pending {r.status.pending ?? 0} · drops {r.status.drops ?? 0} · peers{" "}
              {r.status.peers ?? 0}
            </span>
          )}
          <button onClick={() => onCheck?.(r)}>check</button>
        </li>
      ))}
    </ul>
  )
}
