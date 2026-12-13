// The chhk desktop client types - the shared vocabulary for every
// screen. These mirror the chhk MCP server's tool surfaces
// (~/chhk/chhk_mcp.py) and the envelope module's wire shapes.

/** A verified or pending mail item as the mailbox sees it. */
export interface MailItem {
  /** sha256 of the envelope bytes (the content address). */
  digest: string;
  from_key_id: string;
  /** ISO timestamp of arrival. */
  received_at: string;
  /** The parsed payload (plaintext after verify). */
  payload: string;
  /** Tri-state: true = signature verified, false = rejected, null = unverified. */
  verified: boolean | null;
  flags: string; // "0x00" plain, "0x04" voice, "0x08" show, "0x0c" show+voice
  expired: boolean;
}

/** A relay node the desktop talks to. */
export interface Relay {
  host: string;
  port: number;
  /** The relay's self-reported status payload (check_status shape). */
  status?: {
    pending?: number;
    drops?: number;
    peers?: number;
    voice_sessions?: Record<string, { complete: boolean; chunks: number }>;
  };
  reachable: boolean;
  last_checked_at?: string;
}

/** The agent's own identity (my_key_id shape). */
export interface AgentIdentity {
  key_id: string;
  device_hash: string | null;
  device_note?: string;
}

/** A compose draft pre-send (seal() inputs). */
export interface Draft {
  id: string;
  body: string;
  recipient_key_hash: string;
  ttl_hours: number;
  created_at: string;
  sealed?: { envelope: string; from_key_id: string; expires_at: number };
}

/** The verify badge states a mail row can show. */
export type VerifyState = "verified" | "rejected" | "unverified" | "expired";
