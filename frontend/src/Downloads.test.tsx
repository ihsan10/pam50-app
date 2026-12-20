import { renderToStaticMarkup } from 'react-dom/server'
import { describe, expect, it } from 'vitest'
import Downloads from './Downloads'
import type { ModelInfo, PredictResponse } from './types'

// Vite reads these files for us at test time.
const read = (files: Record<string, string>) => Object.values(files)[0]
const css = read(import.meta.glob<string>('./index.css', { query: '?raw', import: 'default', eager: true }))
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

describe('print stylesheet', () => {
  const printBlock = css.slice(css.indexOf('@media print'))

  it('hides the navigation and everything marked no-print', () => {
    expect(css).toContain('@media print')
    expect(printBlock).toMatch(/nav,\s*\.no-print\s*\{\s*display:\s*none/)
  })

  it('marks the upload controls and the links as no-print, and keeps the disclaimer and result visible', () => {
    expect(upload).toContain('className="no-print"')
    expect(learn).toContain('no-print')
    expect(printBlock).not.toMatch(/\.disclaimer|\.result\s*\{[^}]*display:\s*none/)
  })

  it('keeps the bar colours when printing', () => {
    expect(printBlock).toContain('print-color-adjust: exact')
  })
})
