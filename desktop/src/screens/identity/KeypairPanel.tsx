import type { AgentIdentity } from '../../lib/types'

/**
 * KeypairPanel: the agent's own identity - key id, device pairing,
 * and the backup/export surface.
 */
interface Props {
  identity: AgentIdentity | null
  onExportBackup?: () => void
  onSetDevice?: (hash: string) => void
}

export default function KeypairPanel({ identity, onExportBackup, onSetDevice }: Props) {
  return (
    <section className="keypair" aria-label="identity">
      {identity ? (
        <>
          <p className="key-id">
            <label>key id</label>
            <code>{identity.key_id}</code>
          </p>
          <p className="device">
            <label>device</label>
            {identity.device_hash ? (
              <code>{identity.device_hash}</code>
            ) : (
              <input
                placeholder="device key hash (64 hex)"
                onChange={(e) => onSetDevice?.(e.target.value)}
              />
            )}
          </p>
          <button onClick={onExportBackup}>export identity backup</button>
          {identity.device_note && <p className="note">{identity.device_note}</p>}
        </>
      ) : (
        <p>loading identity…</p>
      )}
    </section>
  )
}
