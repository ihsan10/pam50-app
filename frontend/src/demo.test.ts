import { describe, expect, it } from 'vitest'
import { parseSample } from './csv'

// Vite reads these files for us at test time (no Node file functions needed).
const demos = import.meta.glob<string>('../public/demo/*.csv', {
  query: '?raw',
  import: 'default',
  eager: true,
})
const metaRaw = Object.values(
  import.meta.glob<string>('../../model_bundle/meta.json', {
    query: '?raw',
    import: 'default',
    eager: true,
  }),
)[0]
const genes = (JSON.parse(metaRaw) as { genes: string[] }).genes

describe('demo files', () => {
  it('has the three demos', () => {
    const names = Object.keys(demos).map((p) => p.split('/').pop())
    expect(names.sort()).toEqual(['demo-basal.csv', 'demo-her2.csv', 'demo-luma.csv'])
  })

  for (const [path, text] of Object.entries(demos)) {
    it(`${path.split('/').pop()} is a valid wide sample with all 50 genes and nothing else`, () => {
      const r = parseSample(text, genes)
      expect(r).toMatchObject({ ok: true, layout: 'wide', found: 50, missing: [], extra: [] })
      if (r.ok) {
        // log2(FPKM+0.1) cannot go below log2(0.1)
        for (const v of Object.values(r.values)) expect(v).toBeGreaterThanOrEqual(-3.322)
      }
      // exactly a header line and one data line: no sample or patient names
      expect(text.trim().split(/\r?\n/)).toHaveLength(2)
    })
  }
})