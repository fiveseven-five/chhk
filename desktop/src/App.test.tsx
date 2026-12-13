import { describe, it, expect } from "vitest"
import { render, screen } from "@testing-library/react"
import MailboxList from "./screens/mailbox/MailboxList"
import RelayList from "./screens/relays/RelayList"
import type { MailItem, Relay } from "./lib/types"

const mail: MailItem = {
  digest: "abc123",
  from_key_id: "f".repeat(64),
  received_at: new Date().toISOString(),
  payload: "hello mesh",
  verified: true,
  flags: "0x00",
  expired: false,
}

describe("MailboxList", () => {
  it("renders a mail row with the verify badge and short digest", () => {
    render(<MailboxList items={[mail]} unread={new Set()} />)
    expect(screen.getByText(/✓ verified/)).toBeTruthy()
    expect(screen.getByText("abc123")).toBeTruthy()
    expect(screen.getByText(/hello mesh/)).toBeTruthy()
  })

  it("marks unread items", () => {
    render(<MailboxList items={[mail]} unread={new Set(["abc123"])} />)
    expect(document.querySelector("li.unread")).toBeTruthy()
  })
})

describe("RelayList", () => {
  const relay: Relay = {
    host: "127.0.0.1",
    port: 9000,
    reachable: true,
    status: { pending: 2, drops: 0, peers: 5 },
  }
  it("renders an up relay with its status counts", () => {
    render(<RelayList relays={[relay]} />)
    expect(screen.getByText(/127\.0\.0\.1:9000/)).toBeTruthy()
    expect(screen.getByText(/pending 2/)).toBeTruthy()
    expect(screen.getByText(/● up/)).toBeTruthy()
  })
})
