import { GENERAL_LINKS, SUBTYPE_LINKS } from './learnMore'
import type { LearnLink } from './learnMore'

function LinkList({ links }: { links: LearnLink[] }) {
  return (
    <ul className="learn-links">
      {links.map((l) => (
        <li key={l.url}>
          <a href={l.url} target="_blank" rel="noreferrer">
            {l.title}
          </a>
          <br />
          <span className="note">
            {l.source}. {l.checked ? `Link checked on ${l.checked}.` : 'Link not checked yet.'}
          </span>
        </li>
      ))}
    </ul>
  )
}

// subtype is null when the result is uncertain: no subtype is named, so only the general links show.
function LearnMoreSection({ subtype }: { subtype: string | null }) {
  const subtypeLinks = subtype ? (SUBTYPE_LINKS[subtype] ?? []) : []

  return (
    <section className="result learn-more no-print">
      <h2>Learn more</h2>
      <p>
        These are published research papers and a dataset page. They explain the science and are
        not medical advice. Links open in a new tab.
      </p>

      {subtypeLinks.length > 0 && (
        <>
          <h3>About {subtype}</h3>
          <LinkList links={subtypeLinks} />
        </>
      )}

      <h3>About the method and the data</h3>
      <LinkList links={GENERAL_LINKS} />
    </section>
  )
}

export default LearnMoreSection
