import { describe, it, expect } from "vitest"
import { render, screen, fireEvent } from "@testing-library/react"
import RelayList from "./RelayList"
import RelaysCoverageMap from "./RelaysCoverageMap"
import type { Relay } from "../../lib/types"

function makeRelay(over: Partial<Relay> = {}): Relay {
  return { host: "127.0.0.1", port: 9000, reachable: true, ...over }
}

describe("RelayList", () => {
  it("renders down relays distinctly", () => {
    render(<RelayList relays={[makeRelay({ reachable: false })]} />)
    expect(screen.getByText(/○ down/)).toBeTruthy()
  })

  it("hides the status line until a check returns", () => {
    const { container } = render(<RelayList relays={[makeRelay()]} />)
    expect(container.querySelector(".status")).toBeNull()
  })

  it("shows status counts after a check", () => {
    render(<RelayList relays={[makeRelay({ status: { pending: 3, drops: 1, peers: 7 } })]} />)
    expect(screen.getByText(/pending 3/)).toBeTruthy()
    expect(screen.getByText(/drops 1/)).toBeTruthy()
  })

  it("the check button fires the callback", () => {
    let called = 0
    render(<RelayList relays={[makeRelay()]} onCheck={() => (called += 1)} />)
    fireEvent.click(screen.getByText("check"))
    expect(called).toBe(1)
  })
})

describe("RelaysCoverageMap", () => {
  it("aggregates regions", () => {
    const relays = [
      makeRelay({ host: "127.0.0.1", reachable: true }),
      makeRelay({ host: "192.168.1.5", reachable: true }),
      makeRelay({ host: "10.0.0.9", reachable: false }),
    ]
    render(<RelaysCoverageMap relays={relays} />)
    expect(screen.getByText(/2\/3 up/)).toBeTruthy() // local bucket
  })
})
