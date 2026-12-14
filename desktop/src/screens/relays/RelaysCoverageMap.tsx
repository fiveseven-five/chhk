import type { Relay } from '../../lib/types'

/**
 * RelaysCoverageMap: the relays' geographic coverage view. Renders
 * each relay as a row with its coarse region (derived from the
 * host, when the config carries it) and a coverage summary: how
 * many relays are up, per region. The mesh's redundancy at a
 * glance - no map library, just the structure.
 */
interface RelayWithRegion extends Relay {
  region?: string
}

interface Props {
  relays: RelayWithRegion[]
}

function regionOf(r: RelayWithRegion): string {
  if (r.region) return r.region
  // the coarse fallback: private ranges are "local", everything
  // else buckets by the first octet label
  if (r.host.startsWith("127.") || r.host.startsWith("10.") || r.host.startsWith("192.168.")) {
    return "local"
  }
  return "wan"
}

export default function RelaysCoverageMap({ relays }: Props) {
  const byRegion = new Map<string, { up: number; total: number }>()
  for (const r of relays) {
    const region = regionOf(r)
    const agg = byRegion.get(region) ?? { up: 0, total: 0 }
    agg.total += 1
    if (r.reachable) agg.up += 1
    byRegion.set(region, agg)
  }
  const regions = [...byRegion.entries()].sort((a, b) => b[1].total - a[1].total)
  return (
    <section className="coverage" aria-label="relay coverage">
      <ul>
        {regions.map(([region, agg]) => (
          <li key={region}>
            <span className="region">{region}</span>
            <span className="count">
              {agg.up}/{agg.total} up
            </span>
            <span className="bar">
              <span
                className="fill"
                style={{ width: `${agg.total ? Math.round((agg.up / agg.total) * 100) : 0}%` }}
              />
            </span>
          </li>
        ))}
      </ul>
    </section>
  )
}
