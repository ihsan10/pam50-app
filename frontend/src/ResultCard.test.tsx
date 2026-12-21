import { renderToStaticMarkup } from 'react-dom/server'
import { describe, expect, it } from 'vitest'
import { confidenceBand } from './confidence'
import ResultCard from './ResultCard'
import type { ModelInfo, PredictResponse } from './types'

const model: ModelInfo = {
  version: '2.0.0',
  model_type: 'logistic_regression',
  classes: ['Basal', 'Her2', 'LumA', 'LumB', 'Normal'],
  genes: [],
  input_scale: 'log2(FPKM+0.1)',
  uncertain_below: 0.7,
  metrics: { macro_f1: 0.91, balanced_accuracy: 0.93, per_subtype_recall: {} },
  trained_on: 'test',
  n_train: 1,
  n_test: 1,
  label_note: 'Labels are outputs of the PAM50 algorithm, not clinical truth.',
}

function result(top: string, p: number, uncertain: boolean): PredictResponse {
  const rest = (1 - p) / 4
  const probabilities: Record<string, number> = {}
  for (const c of model.classes) probabilities[c] = c === top ? p : rest
  return { subtype: top, probabilities, uncertain }
}

const html = (r: PredictResponse) => renderToStaticMarkup(<ResultCard result={r} model={model} />)

describe('confidenceBand', () => {
  it('maps probability and the uncertain flag to a band', () => {
    expect(confidenceBand(0.95, false)).toBe('high')
    expect(confidenceBand(0.9, false)).toBe('high')
    expect(confidenceBand(0.8, false)).toBe('moderate')
    expect(confidenceBand(0.5, true)).toBe('uncertain')
  })
})

describe('ResultCard', () => {
  it('shows a confident result with its subtype', () => {
    const out = html(result('LumA', 0.97, false))
    expect(out).toMatch(/<h2[^>]*>LumA<\/h2>/)
    expect(out).toContain('Confidence: High')
    expect(out).not.toContain('not confident enough')
  })

  it('shows a moderate result', () => {
    const out = html(result('LumB', 0.8, false))
    expect(out).toMatch(/<h2[^>]*>LumB<\/h2>/)
    expect(out).toContain('Confidence: Moderate')
  })

  it('does not name a subtype when uncertain, but still lists every probability', () => {
    const out = html(result('LumB', 0.5, true))
    expect(out).toContain('Uncertain: the model is not confident enough')
    expect(out).not.toMatch(/<h2[^>]*>LumB<\/h2>/)
    expect(out).toContain('cut-off of 0.70')
    for (const c of model.classes) expect(out).toContain(c)
  })

  it('warns about the Normal call', () => {
    expect(html(result('Normal', 0.95, false))).toContain('least reliable call')
    expect(html(result('LumA', 0.95, false))).not.toContain('least reliable call')
  })

  it('shows the label note and never claims "% sure"', () => {
    const out = html(result('Basal', 0.95, false))
    expect(out).toContain(model.label_note)
    expect(out).not.toMatch(/% sure|% chance/)
  })
})