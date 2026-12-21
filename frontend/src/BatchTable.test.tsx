import { renderToStaticMarkup } from 'react-dom/server'
import { describe, expect, it } from 'vitest'
import BatchTable from './BatchTable'
import type { BatchEntry } from './batch'
import type { ModelInfo } from './types'

const model = { version: '2.0.0', input_scale: 'x', classes: ['LumA', 'Her2'] } as ModelInfo
const entries: BatchEntry[] = [
  { name: 'S1', values: {}, problem: null, result: { subtype: 'LumA', probabilities: { LumA: 0.95, Her2: 0.05 }, uncertain: false } },
  { name: 'S2', values: {}, problem: null, result: { subtype: 'Her2', probabilities: { LumA: 0.4, Her2: 0.45 }, uncertain: true } },
  { name: 'S3', values: null, problem: 'Missing genes: MKI67.', result: null },
]

describe('BatchTable', () => {
  const out = renderToStaticMarkup(
    <BatchTable entries={entries} model={model} selected={null} onSelect={() => {}} />,
  )

  it('summarises how many were analysed and blocked', () => {
    expect(out).toContain('Overview of 3 samples')
    expect(out).toContain('2 analysed, 1 blocked')
  })

  it('shows subtype, uncertain or blocked with the confidence band and the reason', () => {
    expect(out).toContain('<td>LumA</td><td>High</td>')
    expect(out).toContain('<td>Uncertain</td><td>Uncertain</td>')
    expect(out).toContain('<td>Blocked</td><td></td><td>Missing genes: MKI67.</td>')
  })

  it('makes analysed samples buttons and leaves the blocked one as plain text', () => {
    expect(out.match(/<button class="link-button"/g)).toHaveLength(2)
    expect(out).toContain('<th scope="row">S3</th>')
  })

  it('offers one CSV with all results and stays off the printed page', () => {
    expect(out).toContain('Download all results (CSV)')
    expect(out).toContain('no-print')
  })
})
