import { describe, expect, it } from 'vitest'
import { buildBatchCsv, looksLikeBatch, mergeBatch, parseBatch } from './batch'
import type { BatchEntry } from './batch'
import type { ModelInfo } from './types'

const genes = ['ESR1', 'ERBB2', 'MKI67']

describe('looksLikeBatch', () => {
  it('is false for one sample or the two-column layout', () => {
    expect(looksLikeBatch('ESR1,ERBB2,MKI67\n1,2,3')).toBe(false)
    expect(looksLikeBatch('gene,value\nESR1,1\nERBB2,2\nMKI67,3')).toBe(false)
  })
  it('is true for two or more data rows', () => {
    expect(looksLikeBatch('ESR1,ERBB2,MKI67\n1,2,3\n4,5,6')).toBe(true)
  })
})

describe('parseBatch', () => {
  it('reads sample names from a first column that is not a gene', () => {
    const r = parseBatch('sample,ESR1,ERBB2,MKI67\nA,1,2,3\nB,4,5,6', genes)
    expect(r.ok && r.rows.map((x) => x.name)).toEqual(['A', 'B'])
    expect(r.ok && r.rows[1].values).toEqual({ ESR1: 4, ERBB2: 5, MKI67: 6 })
  })

  it('numbers the samples when there is no name column', () => {
    const r = parseBatch('esr1,ERBB2,MKI67\n1,2,3\n4,5,6', genes)
    expect(r.ok && r.rows.map((x) => x.name)).toEqual(['Sample 1', 'Sample 2'])
  })

  it('blocks only the bad row and says why (3 good, 1 bad)', () => {
    const text = 'id,ESR1,ERBB2,MKI67\na,1,2,3\nb,1,oops,3\nc,1,2,3\nd,1,2,3'
    const r = parseBatch(text, genes)
    if (!r.ok) throw new Error('should parse')
    expect(r.rows.filter((x) => x.values)).toHaveLength(3)
    expect(r.rows[1].values).toBeNull()
    expect(r.rows[1].problem).toBe('The value for ERBB2 is not a number: "oops".')
  })

  it('blocks a row with the wrong number of cells', () => {
    const r = parseBatch('id,ESR1,ERBB2,MKI67\na,1,2,3\nb,1,2', genes)
    expect(r.ok && r.rows[1].problem).toContain('3 values but the header has 4 columns')
  })

  it('blocks every row when a gene column is missing', () => {
    const r = parseBatch('id,ESR1,ERBB2\na,1,2\nb,1,2', genes)
    expect(r.ok && r.rows.every((x) => x.problem === 'Missing genes: MKI67.')).toBe(true)
  })

  it('accepts 200 samples and rejects 201 with a clear message', () => {
    const body = (n: number) =>
      Array.from({ length: n }, (_, i) => `s${i},1,2,3`).join('\n')
    const head = 'id,ESR1,ERBB2,MKI67\n'
    const ok = parseBatch(head + body(200), genes)
    expect(ok.ok && ok.rows).toHaveLength(200)
    const bad = parseBatch(head + body(201), genes)
    expect(bad).toEqual({
      ok: false,
      error: 'The file has 201 samples. At most 200 samples can be analysed at once.',
    })
  })

  it('rejects a repeated gene column and counts ignored columns', () => {
    expect(parseBatch('id,ESR1,esr1,ERBB2,MKI67\na,1,1,2,3\nb,1,1,2,3', genes)).toEqual({
      ok: false,
      error: 'Gene ESR1 appears more than once.',
    })
    const r = parseBatch('id,ESR1,ERBB2,MKI67,note\na,1,2,3,x\nb,1,2,3,y', genes)
    expect(r.ok && r.extra).toEqual(['note'])
  })
})

describe('mergeBatch and CSV', () => {
  const rows = [
    { name: 'a', values: { ESR1: 1 }, problem: null },
    { name: 'blocked', values: null, problem: 'Missing genes: MKI67.' },
    { name: 'c', values: { ESR1: 2 }, problem: null },
    { name: 'd, with comma', values: { ESR1: 3 }, problem: null },
  ]
  const response = {
    results: [
      { name: 'a', ok: true as const, result: { subtype: 'LumA', probabilities: { LumA: 0.95, Her2: 0.05 }, uncertain: false } },
      { name: 'c', ok: false as const, error: 'Values below -3.3219 are impossible' },
      { name: 'd, with comma', ok: true as const, result: { subtype: 'Her2', probabilities: { LumA: 0.4, Her2: 0.45 }, uncertain: true } },
    ],
  }
  const entries: BatchEntry[] = mergeBatch(rows, response)

  it('puts each answer back on its own row, skipping the blocked one', () => {
    expect(entries.map((e) => e.result?.subtype ?? null)).toEqual(['LumA', null, null, 'Her2'])
    expect(entries[2].problem).toContain('impossible')
    expect(entries[1].problem).toBe('Missing genes: MKI67.')
  })

  it('writes one CSV line per sample, with no subtype for uncertain or blocked ones', () => {
    const model = { version: '2.0.0', input_scale: 'log2', classes: ['LumA', 'Her2'] } as ModelInfo
    const csv = buildBatchCsv(entries, model, new Date('2026-01-01T00:00:00Z')).trimEnd().split('\n')
    expect(csv).toHaveLength(5)
    expect(csv[0].startsWith('sample,subtype,uncertain,confidence,probability_LumA,probability_Her2,problem')).toBe(true)
    expect(csv[1].startsWith('a,LumA,false,High,0.95,0.05,,2.0.0')).toBe(true)
    expect(csv[2].startsWith('blocked,,,,,,Missing genes: MKI67.,2.0.0')).toBe(true)
    expect(csv[4].startsWith('"d, with comma",,true,Uncertain,0.4,0.45')).toBe(true)
  })
})
