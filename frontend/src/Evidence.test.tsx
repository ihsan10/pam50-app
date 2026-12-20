import { renderToStaticMarkup } from 'react-dom/server'
import { describe, expect, it } from 'vitest'
import Evidence from './Evidence'
import { barPercent, signed } from './evidenceBars'
import type { ExplainResponse } from './types'

const evidence: ExplainResponse = {
  subtype: 'LumA',
  genes: [
    { gene: 'ESR1', contribution: 2.5, value: 9.1, training_mean: 6.2 },
    { gene: 'MKI67', contribution: -1.25, value: 3.4, training_mean: 4.8 },
  ],
}

const html = renderToStaticMarkup(<Evidence evidence={evidence} />)
const row = (gene: string) => html.split('<li').find((r) => r.includes(`>${gene}<`)) ?? ''

describe('Evidence', () => {
  it('draws a toward bar for a positive contribution', () => {
    const r = row('ESR1')
    expect(r).toContain('class="toward"')
    expect(r).toContain('→ toward LumA (+2.50)')
    expect(r).toContain('width:100%')
  })

  it('draws an away bar, half as long, for a negative contribution', () => {
    const r = row('MKI67')
    expect(r).toContain('class="away"')
    expect(r).toContain('← away from LumA (-1.25)')
    expect(r).toContain('width:50%')
  })

  it('writes out every gene with its value and the training mean', () => {
    expect(row('ESR1')).toContain('Value 9.10, training mean 6.20')
    expect(row('MKI67')).toContain('Value 3.40, training mean 4.80')
  })

  it('takes the number of genes from the data, not from the code', () => {
    expect(html).toContain('These are the 2 genes')
  })

  it('says these are patterns, not causes, and claims nothing medical', () => {
    expect(html).toContain('patterns the model uses, not causes')
    expect(html).not.toMatch(/because|due to|drives|leads to|diagnos|treat|therap|prognos|clinical/i)
  })
})

describe('bar helpers', () => {
  it('scales to the longest bar and survives an all-zero list', () => {
    expect(barPercent(-1, 4)).toBe(25)
    expect(barPercent(0, 0)).toBe(0)
  })

  it('writes the sign out', () => {
    expect(signed(1.234)).toBe('+1.23')
    expect(signed(-0.5)).toBe('-0.50')
  })
})
