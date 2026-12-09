import { describe, expect, it } from 'vitest'
import { parseSample } from './csv'

const GENES = ['ESR1', 'ERBB2', 'MKI67']

describe('parseSample', () => {
  it('reads the wide layout', () => {
    const r = parseSample('ESR1,ERBB2,MKI67\n5.1,2.2,-1.5\n', GENES)
    expect(r).toMatchObject({ ok: true, layout: 'wide', found: 3, missing: [], extra: [] })
    if (r.ok) expect(r.values).toEqual({ ESR1: 5.1, ERBB2: 2.2, MKI67: -1.5 })
  })

  it('reads the long layout', () => {
    const r = parseSample('gene,value\nESR1,5.1\nERBB2,2.2\nMKI67,-1.5\n', GENES)
    expect(r).toMatchObject({ ok: true, layout: 'long', found: 3, missing: [] })
  })

  it('lists missing genes', () => {
    const r = parseSample('ESR1,ERBB2\n5.1,2.2', GENES)
    expect(r).toMatchObject({ ok: true, found: 2, missing: ['MKI67'] })
  })

  it('ignores extra genes and extra columns but reports them', () => {
    const r = parseSample('sample,ESR1,ERBB2,MKI67,GAPDH\nS1,5.1,2.2,-1.5,9\n', GENES)
    expect(r).toMatchObject({ ok: true, found: 3, extra: ['sample', 'GAPDH'] })
  })

  it('rejects a non-numeric value and names the gene', () => {
    const r = parseSample('ESR1,ERBB2,MKI67\n5.1,abc,-1.5', GENES)
    expect(r.ok).toBe(false)
    if (!r.ok) expect(r.error).toContain('ERBB2')
  })

  it('rejects Infinity, NaN and empty cells', () => {
    expect(parseSample('ESR1,ERBB2,MKI67\n5.1,Infinity,1', GENES).ok).toBe(false)
    expect(parseSample('ESR1,ERBB2,MKI67\n5.1,NaN,1', GENES).ok).toBe(false)
    expect(parseSample('ESR1,ERBB2,MKI67\n5.1,,1', GENES).ok).toBe(false)
  })

  it('rejects two data rows', () => {
    const r = parseSample('ESR1,ERBB2,MKI67\n1,2,3\n4,5,6', GENES)
    expect(r.ok).toBe(false)
    if (!r.ok) expect(r.error).toContain('One sample per file')
  })

  it('ignores letter case in gene names', () => {
    const r = parseSample('esr1,Erbb2,mki67\n1,2,3', GENES)
    expect(r).toMatchObject({ ok: true, found: 3, missing: [] })
  })

  it('handles Windows line endings, a BOM, quotes and exponents', () => {
    const r = parseSample('\uFEFF"ESR1","ERBB2","MKI67"\r\n1e1,2,-3.5E0\r\n', GENES)
    expect(r).toMatchObject({ ok: true, found: 3 })
    if (r.ok) expect(r.values.ESR1).toBe(10)
  })

  it('rejects an empty file and a duplicate gene', () => {
    expect(parseSample('', GENES).ok).toBe(false)
    expect(parseSample('ESR1,ESR1\n1,2', GENES).ok).toBe(false)
  })
})