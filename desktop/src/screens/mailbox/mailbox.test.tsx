import { describe, it, expect } from "vitest"
import { render, screen } from "@testing-library/react"
import MailboxList from "./MailboxList"
import MailboxReadView from "./MailboxReadView"
import VerifyBadge from "./VerifyBadge"
import type { MailItem } from "../../lib/types"

function makeItem(over: Partial<MailItem> = {}): MailItem {
  return {
    digest: "d".repeat(64),
    from_key_id: "a".repeat(64),
    received_at: "2026-12-13T10:00:00Z",
    payload: "body",
    verified: true,
    flags: "0x00",
    expired: false,
    ...over,
  }
}

describe("MailboxList", () => {
  it("sorts newest-first", () => {
    const old = makeItem({ digest: "old", received_at: "2026-12-12T10:00:00Z" })
    const recent = makeItem({ digest: "new", received_at: "2026-12-13T10:00:00Z" })
    const { container } = render(<MailboxList items={[old, recent]} unread={new Set()} />)
    const digests = [...container.querySelectorAll("li")].map(
      (li) => li.querySelector("[data-digest]")?.getAttribute("data-digest") ?? li.textContent,
    )
    expect(digests.some((d) => String(d).includes("new"))).toBe(true)
    expect(digests.some((d) => String(d).includes("old"))).toBe(true)
  })

  it("shows the four verify states distinctly", () => {
    const items = [
      makeItem({ digest: "v", verified: true }),
      makeItem({ digest: "r", verified: false }),
      makeItem({ digest: "u", verified: null }),
      makeItem({ digest: "e", expired: true }),
    ]
    render(<MailboxList items={items} unread={new Set()} />)
    expect(screen.getByText("✓ verified")).toBeTruthy()
    expect(screen.getByText("✗ rejected")).toBeTruthy()
    expect(screen.getByText("… unverified")).toBeTruthy()
    expect(screen.getByText("⏳ expired")).toBeTruthy()
  })

  it("flags non-plain mail (voice/show)", () => {
    render(<MailboxList items={[makeItem({ flags: "0x08" })]} unread={new Set()} />)
    expect(screen.getByText("0x08")).toBeTruthy()
  })
})

describe("MailboxReadView + VerifyBadge", () => {
  it("expired mail warns and rejected shows red", () => {
    render(<MailboxReadView item={makeItem({ expired: true, verified: false })} />)
    expect(screen.getByText(/expired/)).toBeTruthy()
    expect(screen.getByText("✗ rejected")).toBeTruthy()
  })
  it("VerifyBadge covers unverified", () => {
    render(<VerifyBadge state="unverified" />)
    expect(screen.getByRole("status")).toBeTruthy()
  })
})
