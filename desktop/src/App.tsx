import { useState } from 'react'
import MailboxList from './screens/mailbox/MailboxList'
import RelayList from './screens/relays/RelayList'
import KeypairPanel from './screens/identity/KeypairPanel'
import ComposeDraft from './screens/compose/ComposeDraft'

type Screen = "mailbox" | "relays" | "identity" | "compose"

const TABS: { id: Screen; label: string }[] = [
  { id: "mailbox", label: "Mailbox" },
  { id: "compose", label: "Compose" },
  { id: "relays", label: "Relays" },
  { id: "identity", label: "Identity" },
]

export default function App() {
  const [screen, setScreen] = useState<Screen>("mailbox")
  return (
    <div className="app">
      <nav aria-label="screens">
        {TABS.map((t) => (
          <button
            key={t.id}
            aria-current={screen === t.id ? "page" : undefined}
            onClick={() => setScreen(t.id)}
          >
            {t.label}
          </button>
        ))}
      </nav>
      <main>
        {screen === "mailbox" && <MailboxList items={[]} unread={new Set()} />}
        {screen === "compose" && <ComposeDraft />}
        {screen === "relays" && <RelayList relays={[]} />}
        {screen === "identity" && <KeypairPanel identity={null} />}
      </main>
    </div>
  )
}
