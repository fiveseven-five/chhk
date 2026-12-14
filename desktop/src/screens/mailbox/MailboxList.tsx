import React, { useState, useEffect, useRef } from 'react'
import type { MailItem, VerifyState } from '../../lib/types'

/**
 * MailboxList: the content-addressed mail list.
 *
 * - Virtual scroll (windowed rendering) so large inboxes stay smooth.
 * - Unread mail rendered bold with a marker.
 * - Per-item sender (key id), date, and verify badge (from the actual
 *   Ed25519 verification state).
 * - Digest shown as the short content address.
 */

function verifyState(item: MailItem): VerifyState {
  if (item.expired) return 'expired'
  if (item.verified === true) return 'verified'
  if (item.verified === false) return 'rejected'
  return 'unverified'
}

const BADGE: Record<VerifyState, string> = {
  verified: '✓ verified',
  rejected: '✗ rejected',
  unverified: '… unverified',
  expired: '⏳ expired',
}

const BADGE_CLASS: Record<VerifyState, string> = {
  verified: 'verify-verified',
  rejected: 'verify-rejected',
  unverified: 'verify-unverified',
  expired: 'verify-expired',
}

interface Props {
  items: MailItem[]
  unread: Set<string>
  /** Row height in px (used for virtual scroll math). */
  rowHeight?: number
  /** How many rows to render above/below the viewport. */
  overscan?: number
  onOpen?: (digest: string) => void
}

/** Short content address (digest) for display. */
function shortDigest(digest: string): string {
  return digest.slice(0, 12)
}

/** Short key id for display. */
function shortKeyId(keyId: string): string {
  return keyId.slice(0, 16)
}

/**
 * A single mail row.
 */
function MailRow({
  item,
  isUnread,
  onOpen,
}: {
  item: MailItem
  isUnread: boolean
  onOpen?: (digest: string) => void
}) {
  const state = verifyState(item)
  return (
    <li
      key={item.digest}
      data-digest={item.digest}
      className={isUnread ? 'mailbox-row unread' : 'mailbox-row'}
    >
      <button
        type="button"
        className="mailbox-row__btn"
        onClick={() => onOpen?.(item.digest)}
      >
        <span className="mailbox-row__from">{shortKeyId(item.from_key_id)}</span>
        <span className="mailbox-row__date">{item.received_at}</span>
        <span className={`mailbox-row__verify ${BADGE_CLASS[state]}`}>
          {BADGE[state]}
        </span>
        {item.flags !== '0x00' && (
          <span className="mailbox-row__flags">{item.flags}</span>
        )}
        <span className="mailbox-row__digest">{shortDigest(item.digest)}</span>
        <span className="mailbox-row__preview">{item.payload.slice(0, 80)}</span>
      </button>
    </li>
  )
}

/**
 * MailboxList with virtual scroll.
 *
 * Only the rows within the viewport (plus an overscan buffer) are
 * rendered; the container keeps its full height so the scrollbar is
 * accurate.
 */
export default function MailboxList({
  items,
  unread,
  rowHeight = 64,
  overscan = 5,
  onOpen,
}: Props) {
  const sorted = [...items].sort(
    (a, b) => Date.parse(b.received_at) - Date.parse(a.received_at),
  )

  const total = sorted.length
  const totalHeight = total * rowHeight

  const [scrollTop, setScrollTop] = useState(0)
  const [viewportHeight, setViewportHeight] = useState(0)
  const listRef = useRef<HTMLDivElement>(null)

  useEffect(() => {
    const el = listRef.current
    if (!el) return
    const onScroll = () => setScrollTop(el.scrollTop)
    const onResize = () => setViewportHeight(el.clientHeight)
    onScroll()
    onResize()
    el.addEventListener('scroll', onScroll)
    window.addEventListener('resize', onResize)
    return () => {
      el.removeEventListener('scroll', onScroll)
      window.removeEventListener('resize', onResize)
    }
  }, [])

  const visibleStart = Math.max(0, Math.floor(scrollTop / rowHeight) - overscan)
  const visibleEnd = Math.min(total, Math.ceil((scrollTop + viewportHeight) / rowHeight) + overscan)
  const visibleItems = sorted.slice(visibleStart, visibleEnd)

  return (
    <div className="mailbox-list" aria-label="mailbox">
      <div
        ref={listRef}
        className="mailbox-list__viewport"
        style={{ height: '100%', overflowY: 'auto' }}
      >
        <ul className="mailbox-list__list" style={{ height: totalHeight }}>
          {visibleItems.map((item) => {
            const idx = sorted.indexOf(item)
            return (
              <li
                key={item.digest}
                style={{
                  position: 'absolute',
                  top: idx * rowHeight,
                  height: rowHeight,
                  width: '100%',
                }}
              >
                <MailRow item={item} isUnread={unread.has(item.digest)} onOpen={onOpen} />
              </li>
            )
          })}
        </ul>
      </div>
    </div>
  )
}
