import { renderToStaticMarkup } from 'react-dom/server'
import { describe, expect, it } from 'vitest'
import ModelCard from './ModelCard'
import type { ModelInfo } from './types'

// Made-up numbers, deliberately unlike the real model, so a number typed into the page cannot pass by luck.
const modelA: ModelInfo = {
  version: '7.3.1',
  model_type: 'logistic_regression',
  classes: ['Basal', 'Her2', 'LumA'],
  genes: ['G1', 'G2', 'G3', 'G4', 'G5', 'G6', 'G7'],
  input_scale: 'log2(X+0.4)',
  uncertain_below: 0.61,
  metrics: {
    macro_f1: 0.812,
    balanced_accuracy: 0.834,
    per_subtype_recall: { Basal: 0.711, Her2: 0.722, LumA: 0.733 },
  },
  trained_on: 'cohort ZZ-9 (made up, 2031)',
  n_train: 1234,
  n_test: 567,
  label_note: 'Made-up label note 8.',
}

const modelB: ModelInfo = {
  ...modelA,
  version: '4.4.4',
  uncertain_below: 0.55,
  metrics: { macro_f1: 0.655, balanced_accuracy: 0.644, per_subtype_recall: { Basal: 0.599, Her2: 0.588, LumA: 0.577 } },
  n_train: 9876,
  n_test: 5432,
}

const html = (m: ModelInfo) => renderToStaticMarkup(<ModelCard model={m} />)

describe('ModelCard numbers come from the data', () => {
  it('shows every number from the model data', () => {
    const out = html(modelA)
    for (const text of ['7.3.1', '0.812', '0.834', '0.711', '0.722', '0.733', '1,234', '567', '0.61']) {
      expect(out).toContain(text)
    }
    expect(out).toContain('log2(X+0.4)')
    expect(out).toContain('cohort ZZ-9 (made up, 2031)')
    expect(out).toContain('Made-up label note 8.')
    expect(out).toContain('7 genes')
    expect(out).toContain('3 subtypes')
  })

  it('changes when the data change', () => {
    const out = html(modelB)
    for (const text of ['4.4.4', '0.655', '0.644', '0.599', '9,876', '5,432', '0.55']) {
      expect(out).toContain(text)
    }
    for (const text of ['7.3.1', '0.812', '0.834', '1,234', '0.61']) {
      expect(out).not.toContain(text)
    }
  })

  it('has no digit in its text except the ones from the data (and the names PAM50 and F1)', () => {
    let text = html(modelA).replace(/<[^>]*>/g, ' ').replace(/PAM50|F1/g, '')
    const fromData = [
      '7.3.1', 'log2(X+0.4)', 'cohort ZZ-9 (made up, 2031)', 'Made-up label note 8.', '0.812', '0.834',
      '0.711', '0.722', '0.733', '1,234', '567', '0.61', 'Her2', 'G1', 'G2', 'G3', 'G4', 'G5', 'G6', 'G7', '7', '3',
    ]
    for (const s of fromData.sort((a, b) => b.length - a.length)) text = text.split(s).join(' ')
    expect(text).not.toMatch(/\d/)
  })
})

describe('ModelCard content', () => {
  const out = html(modelA)

  it('covers every limit the issue asks for', () => {
    expect(out).toContain('Agreement, not truth')
    expect(out).toContain('One cohort')
    expect(out).toContain('Normal is the weakest call')
    expect(out).toContain('Mid-range probabilities are over-confident')
    expect(out).toContain('cannot be fully checked')
    expect(out).toContain('Research use only')
    expect(out).toContain('not a diagnosis')
  })

  it('never writes "% sure" or "% chance"', () => {
    expect(out).not.toMatch(/% sure|% chance/)
  })

  it('links to the full model notes on GitHub', () => {
    expect(out).toContain('href="https://github.com/ihsan10/pam50-app/blob/main/docs/model-notes.md"')
  })

  it('lists recall as a table with column and row headers', () => {
    expect(out).toContain('<th scope="col">Recall</th>')
    expect(out).toContain('<th scope="row">Basal</th>')
  })
})
