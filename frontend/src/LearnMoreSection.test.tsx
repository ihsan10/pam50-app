import { renderToStaticMarkup } from 'react-dom/server'
import { describe, expect, it } from 'vitest'
import LearnMoreSection from './LearnMoreSection'
import { GENERAL_LINKS, SUBTYPE_LINKS } from './learnMore'
import type { LearnLink } from './learnMore'

const SUBTYPES = ['Basal', 'Her2', 'LumA', 'LumB', 'Normal']
const everyLink = (): LearnLink[] => [...GENERAL_LINKS, ...Object.values(SUBTYPE_LINKS).flat()]

describe('learnMore data', () => {
  it('has 2 to 3 links for each subtype and no other subtype', () => {
    expect(Object.keys(SUBTYPE_LINKS).sort()).toEqual([...SUBTYPES].sort())
    for (const s of SUBTYPES) {
      expect(SUBTYPE_LINKS[s].length, s).toBeGreaterThanOrEqual(2)
      expect(SUBTYPE_LINKS[s].length, s).toBeLessThanOrEqual(3)
    }
  })

  it('has the 2 general links: the PAM50 method paper and the GSE96058 page on GEO', () => {
    expect(GENERAL_LINKS).toHaveLength(2)
    expect(GENERAL_LINKS.map((l) => l.url).join(' ')).toContain('ncbi.nlm.nih.gov/geo/query/acc.cgi?acc=GSE96058')
    expect(GENERAL_LINKS.map((l) => l.title).join(' ')).toContain('PAM50 method paper')
  })

  it('uses https for every link', () => {
    for (const l of everyLink()) {
      expect(new URL(l.url).protocol, l.url).toBe('https:')
    }
  })

  it('records a real date, or null for a link nobody has opened yet', () => {
    for (const l of everyLink()) {
      if (l.checked === null) continue
      expect(l.checked, l.url).toMatch(/^\d{4}-\d{2}-\d{2}$/)
      expect(Number.isNaN(Date.parse(l.checked)), l.url).toBe(false)
    }
  })

  it('lists no link twice for one subtype, and every link has a title and a source', () => {
    for (const links of [GENERAL_LINKS, ...Object.values(SUBTYPE_LINKS)]) {
      expect(new Set(links.map((l) => l.url)).size).toBe(links.length)
    }
    for (const l of everyLink()) {
      expect(l.title.length).toBeGreaterThan(0)
      expect(l.source.length).toBeGreaterThan(0)
    }
  })

  it('has no wording about treatment or advice in any title', () => {
    for (const l of everyLink()) {
      expect(l.title, l.url).not.toMatch(/treat|therap|drug|medicat|dose|advice|guideline|patient/i)
    }
  })
})

describe('LearnMoreSection', () => {
  it('shows the links for the predicted subtype and the general links, opening in a new tab', () => {
    const out = renderToStaticMarkup(<LearnMoreSection subtype="Basal" />)
    expect(out).toContain('About Basal')
    for (const l of [...SUBTYPE_LINKS.Basal, ...GENERAL_LINKS]) {
      expect(out).toContain(`href="${l.url}"`)
    }
    expect(out.match(/<a /g)).toHaveLength(SUBTYPE_LINKS.Basal.length + GENERAL_LINKS.length)
    expect(out.match(/target="_blank" rel="noreferrer"/g)).toHaveLength(
      SUBTYPE_LINKS.Basal.length + GENERAL_LINKS.length,
    )
  })

  it('does not show the links of another subtype', () => {
    const out = renderToStaticMarkup(<LearnMoreSection subtype="Basal" />)
    const onlyOther = SUBTYPE_LINKS.Normal.filter((l) => !SUBTYPE_LINKS.Basal.includes(l) && !GENERAL_LINKS.includes(l))
    expect(onlyOther.length).toBeGreaterThan(0)
    for (const l of onlyOther) expect(out).not.toContain(l.url)
  })

  it('shows only the general links when no subtype is named (uncertain result)', () => {
    const out = renderToStaticMarkup(<LearnMoreSection subtype={null} />)
    expect(out).not.toContain('About Basal')
    expect(out.match(/<a /g)).toHaveLength(GENERAL_LINKS.length)
  })

  it('says these are not medical advice and shows the check date, or that it is missing', () => {
    const out = renderToStaticMarkup(<LearnMoreSection subtype="LumA" />)
    expect(out).toContain('not medical advice')
    expect(out).toContain('Link checked on 2026-12-20.')
    expect(out).toContain('Link not checked yet.')
  })
})
