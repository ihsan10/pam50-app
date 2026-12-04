import { describe, expect, it } from 'vitest'
import { parseText } from './csv'

const G = ['ESR1', 'ERBB2', 'MKI67', 'PGR', 'NDC80', 'ORC6', 'KRT5', 'KRT14', 'KRT17', 'FOXA1', 'MYC', 'EGFR']

describe('parseText', () => {
  it('reads samples as rows and drops other genes', () => {
    const csv = `id,${G.join(',')},TP53\ns1,${G.map((_, i) => i).join(',')},9\ns2,${G.map(() => 1).join(',')},9`
    const r = parseText(csv, G)
    expect(r.layout).toBe('samples-as-rows')
    expect(r.samples).toHaveLength(2)
    expect(Object.keys(r.samples[0].genes)).toHaveLength(12)
    expect(r.ignoredGenes).toBe(1)
    expect(r.samples[0].genes.ERBB2).toBe(1)
  })
  it('reads genes as rows and applies aliases', () => {
    const rows = G.map(g => `${g === 'NDC80' ? 'KNTC2' : g.toLowerCase()},1,2`)
    const r = parseText(`gene,a,b\n${rows.join('\n')}\nTP53,5,5`, G)
    expect(r.layout).toBe('genes-as-rows')
    expect(r.samples.map(s => s.id)).toEqual(['a', 'b'])
    expect(r.samples[1].genes.NDC80).toBe(2)
    expect(r.ignoredGenes).toBe(1)
  })
  it('keeps text values so the server can report them', () => {
    const r = parseText(`id,${G.join(',')}\ns1,abc,${G.slice(1).map(() => 1).join(',')}`, G)
    expect(r.samples[0].genes.ESR1).toBe('abc')
  })
  it('turns blanks into null', () => {
    const r = parseText(`id,${G.join(',')}\ns1,,${G.slice(1).map(() => 1).join(',')}`, G)
    expect(r.samples[0].genes.ESR1).toBeNull()
  })
  it('warns about duplicate columns', () => {
    const r = parseText(`id,${G.join(',')},ESR1\ns1,${G.map(() => 1).join(',')},7`, G)
    expect(r.warnings.join(' ')).toContain('ESR1')
    expect(r.samples[0].genes.ESR1).toBe(1)
  })
  it('rejects files with no known genes', () => {
    expect(() => parseText('a,b\n1,2', G)).toThrow(/No PAM50 genes/)
  })
  it('caps samples', () => {
    const rows = Array.from({ length: 1005 }, (_, i) => `s${i},${G.map(() => 1).join(',')}`).join('\n')
    const r = parseText(`id,${G.join(',')}\n${rows}`, G)
    expect(r.samples).toHaveLength(1000)
    expect(r.warnings[0]).toContain('1,000')
  })
})
