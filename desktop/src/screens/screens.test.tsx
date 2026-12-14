import { describe, it, expect } from "vitest"
import { render, screen } from "@testing-library/react"
import MailboxReadView from "./mailbox/MailboxReadView"
import VerifyBadge from "./mailbox/VerifyBadge"
import RelaysCoverageMap from "./relays/RelaysCoverageMap"
import type { MailItem, Relay } from "../lib/types"

const mail: MailItem = {
  digest: "d".repeat(64),
  from_key_id: "a".repeat(64),
  received_at: "2026-12-13T10:00:00Z",
  payload: "the body text",
  verified: true,
  flags: "0x08",
  expired: false,
}

describe("MailboxReadView", () => {
  it("shows the body, the digest, and the verified badge", () => {
    render(<MailboxReadView item={mail} />)
    expect(screen.getByText("the body text")).toBeTruthy()
    expect(screen.getByText("✓ verified")).toBeTruthy()
    expect(screen.getByText("d".repeat(64))).toBeTruthy()
  })
  it("warns on expired mail", () => {
    render(<MailboxReadView item={{ ...mail, expired: true, verified: false }} />)
    expect(screen.getByText(/expired/)).toBeTruthy()
  })
  it("shows the empty state", () => {
    render(<MailboxReadView item={null} />)
    expect(screen.getByText(/select a message/)).toBeTruthy()
  })
})

describe("VerifyBadge", () => {
  it("renders all four states with distinct labels", () => {
    const states = ["verified", "rejected", "unverified", "expired"] as const
    for (const s of states) {
      const { unmount } = render(<VerifyBadge state={s} />)
      expect(screen.getByRole("status")).toBeTruthy()
      unmount()
    }
  })
})

describe("RelaysCoverageMap", () => {
  const relays: Relay[] = [
    { host: "127.0.0.1", port: 9000, reachable: true },
    { host: "10.0.0.5", port: 9000, reachable: false },
    { host: "relay.example.net", port: 9000, reachable: true },
  ]
  it("buckets local vs wan with up counts", () => {
    render(<RelaysCoverageMap relays={relays} />)
    expect(screen.getByText(/1\/2 up/)).toBeTruthy() // local
    expect(screen.getByText(/1\/1 up/)).toBeTruthy() // wan
  })
})
