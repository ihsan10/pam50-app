import { renderToStaticMarkup } from 'react-dom/server'
import { describe, expect, it } from 'vitest'
import Downloads from './Downloads'
import type { ModelInfo, PredictResponse } from './types'

// Vite reads these files for us at test time.
const read = (files: Record<string, string>) => Object.values(files)[0]
const upload = read(import.meta.glob<string>('./Upload.tsx', { query: '?raw', import: 'default', eager: true }))
const learn = read(
  import.meta.glob<string>('./LearnMoreSection.tsx', { query: '?raw', import: 'default', eager: true }),
)

const model = { version: '2.0.0', input_scale: 'x', label_note: 'n' } as ModelInfo
const result: PredictResponse = { subtype: 'LumA', probabilities: { LumA: 0.9 }, uncertain: false }

describe('Downloads', () => {
  const out = renderToStaticMarkup(<Downloads result={result} model={model} />)

  it('has the three buttons', () => {
    expect(out).toContain('>Download JSON<')
    expect(out).toContain('>Download CSV<')
    expect(out).toContain('>Print / save as PDF<')
  })

  it('is left out of the printed page, and says the files carry the version and disclaimer', () => {
    expect(out).toContain('no-print')
    expect(out).toContain('model version')
    expect(out).toContain('disclaimer')
  })
})

// The print stylesheet itself (index.css) cannot be read in tests, because vitest empties CSS files.
// What can be checked is that the parts that must not be printed carry the no-print marker.
describe('print marker', () => {
  it('is on the upload controls and on the links section', () => {
    expect(upload).toContain('className="no-print"')
    expect(learn).toContain('no-print')
  })
})
