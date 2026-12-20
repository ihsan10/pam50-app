import { renderToStaticMarkup } from 'react-dom/server'
import { describe, expect, it } from 'vitest'
import Reliability from './Reliability'
import type { ModelInfo, PredictResponse } from './types'

// Made-up numbers, unlike the real model, so a number typed into the page cannot pass by luck.
const model: ModelInfo = {
  version: '1',
  model_type: 'logistic_regression',
  classes: ['Basal', 'LumA', 'Normal'],
  genes: [],
  input_scale: 'x',
  uncertain_below: 0.61,
  metrics: {
    macro_f1: 0.5,
    balanced_accuracy: 0.5,
    per_subtype_recall: { Basal: 0.911, LumA: 0.743, Normal: 0.512 },
  },
  trained_on: 'test',
  n_train: 1,
  n_test: 1,
  label_note: 'note',
}

function result(top: string, p: number, uncertain: boolean): PredictResponse {
  const rest = (1 - p) / 2
  const probabilities: Record<string, number> = {}
  for (const c of model.classes) probabilities[c] = c === top ? p : rest
  return { subtype: top, probabilities, uncertain }
}

const html = (r: PredictResponse, m: ModelInfo = model) =>
  renderToStaticMarkup(<Reliability result={r} model={m} />)

describe('Reliability: recall for the predicted subtype', () => {
  it('shows the recall of the predicted subtype from the model data, and no other', () => {
    const out = html(result('LumA', 0.8, false))
    expect(out).toContain('How often the model agrees on LumA')
    expect(out).toContain('about 74 out of every 100')
    expect(out).not.toContain('91')
    expect(out).not.toContain('51')
  })

  it('follows the data: other recall values give other numbers', () => {
    const other: ModelInfo = {
      ...model,
      metrics: { ...model.metrics, per_subtype_recall: { Basal: 0.2, LumA: 0.386, Normal: 0.9 } },
    }
    const out = html(result('LumA', 0.8, false), other)
    expect(out).toContain('about 39 out of every 100')
    expect(out).not.toContain('74')
  })

  it('names no subtype and shows no recall when the result is uncertain', () => {
    const out = html(result('LumA', 0.5, true))
    expect(out).not.toContain('out of every 100')
    expect(out).not.toContain('How often the model agrees')
    expect(out).toContain('names no subtype')
  })
})

describe('Reliability: bands', () => {
  it('writes the cut-off from the model data and marks the band of this result', () => {
    const moderate = html(result('LumA', 0.8, false))
    expect(moderate).toContain('below 0.61')
    expect(moderate).toMatch(/class="current"><strong>Moderate\./)
    expect(moderate).toContain('This is your result.')
    expect(moderate.match(/class="current"/g)).toHaveLength(1)
    expect(html(result('LumA', 0.95, false))).toMatch(/class="current"><strong>High\./)
    expect(html(result('LumA', 0.5, true))).toMatch(/class="current"><strong>Uncertain\./)
  })

  it('explains the middle-probability problem in plain words', () => {
    const out = html(result('LumA', 0.8, false))
    expect(out).toContain('more sure than it')
    expect(out).toContain('not the chance that the answer is right')
  })
})

describe('Reliability: wording', () => {
  it('warns about Normal only when Normal is the call', () => {
    expect(html(result('Normal', 0.8, false))).toContain('weakest of the model')
    expect(html(result('LumA', 0.8, false))).not.toContain('weakest of the model')
  })

  it('never says "percent sure" and never implies a diagnosis', () => {
    for (const r of [result('LumA', 0.95, false), result('Normal', 0.8, false), result('LumA', 0.5, true)]) {
      const out = html(r)
      expect(out).not.toMatch(/% sure|% chance|percent sure|percent chance/i)
      expect(out).toContain('not a diagnosis')
      expect(out).not.toMatch(/(?<!not a )diagnos/i)
      expect(out).toContain('Research use only')
    }
  })
})
