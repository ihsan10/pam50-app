import { describe, expect, it } from 'vitest'
import { buildResultCsv, buildResultJson, DISCLAIMER, resultFileName } from './download'
import type { ModelInfo, PredictResponse } from './types'

const model: ModelInfo = {
  version: '7.3.1',
  model_type: 'logistic_regression',
  classes: ['Basal', 'Her2', 'LumA'],
  genes: [],
  input_scale: 'log2(X+0.4)',
  uncertain_below: 0.7,
  metrics: { macro_f1: 0.5, balanced_accuracy: 0.5, per_subtype_recall: {} },
  trained_on: 'test',
  n_train: 1,
  n_test: 1,
  // a comma and double quotes: both must survive a round trip through CSV
  label_note: 'Labels are outputs of the "PAM50" algorithm (Parker method), not clinical truth.',
}

const result: PredictResponse = {
  subtype: 'LumA',
  probabilities: { Basal: 0.01, Her2: 0.04, LumA: 0.95 },
  uncertain: false,
}

const uncertain: PredictResponse = {
  subtype: 'LumA',
  probabilities: { Basal: 0.3, Her2: 0.2, LumA: 0.5 },
  uncertain: true,
}

// 20 December 2026, 15:30 on the clock of whoever runs the test, so the file name does not depend on the time zone
const now = new Date(2026, 11, 20, 15, 30, 0)

// A small CSV reader for the tests: understands quoted cells and doubled quotes.
function parseCsvLine(line: string): string[] {
  const cells: string[] = []
  let current = ''
  let quoted = false
  for (let i = 0; i < line.length; i++) {
    const c = line[i]
    if (quoted) {
      if (c === '"' && line[i + 1] === '"') {
        current += '"'
        i++
      } else if (c === '"') {
        quoted = false
      } else {
        current += c
      }
    } else if (c === '"') {
      quoted = true
    } else if (c === ',') {
      cells.push(current)
      current = ''
    } else {
      current += c
    }
  }
  cells.push(current)
  return cells
}

describe('buildResultJson', () => {
  it('has the subtype, probabilities, flag, model version, scale, time, label note and disclaimer', () => {
    const out = buildResultJson(result, model, now)
    expect(out).toEqual({
      subtype: 'LumA',
      probabilities: { Basal: 0.01, Her2: 0.04, LumA: 0.95 },
      uncertain: false,
      model_version: '7.3.1',
      input_scale: 'log2(X+0.4)',
      timestamp: now.toISOString(),
      label_note: model.label_note,
      disclaimer: DISCLAIMER,
    })
  })

  it('names no subtype for an uncertain result, like the result card', () => {
    const out = buildResultJson(uncertain, model, now)
    expect(out.subtype).toBeNull()
    expect(out.uncertain).toBe(true)
    expect(out.probabilities).toEqual(uncertain.probabilities)
  })

  it('survives being written as JSON text and read back', () => {
    const out = buildResultJson(result, model, now)
    expect(JSON.parse(JSON.stringify(out, null, 2))).toEqual(out)
  })

  it('says research use only and not a diagnosis', () => {
    expect(DISCLAIMER).toContain('Research use only')
    expect(DISCLAIMER).toContain('not a diagnosis')
  })
})

describe('buildResultCsv', () => {
  const lines = buildResultCsv(result, model, now).trimEnd().split('\n')

  it('is a header line and one data line, with the same number of cells', () => {
    expect(lines).toHaveLength(2)
    expect(parseCsvLine(lines[0])).toHaveLength(parseCsvLine(lines[1]).length)
  })

  it('holds the same values as the JSON, one column each', () => {
    const header = parseCsvLine(lines[0])
    const row = parseCsvLine(lines[1])
    const get = (name: string) => row[header.indexOf(name)]
    const json = buildResultJson(result, model, now)
    expect(get('subtype')).toBe('LumA')
    expect(get('uncertain')).toBe('false')
    expect(get('model_version')).toBe('7.3.1')
    expect(get('input_scale')).toBe('log2(X+0.4)')
    expect(get('timestamp')).toBe(json.timestamp)
    expect(get('disclaimer')).toBe(DISCLAIMER)
    expect(Number(get('probability_Basal'))).toBe(0.01)
    expect(Number(get('probability_Her2'))).toBe(0.04)
    expect(Number(get('probability_LumA'))).toBe(0.95)
  })

  it('quotes a cell with a comma or quotes, so a spreadsheet reads it back unchanged', () => {
    const header = parseCsvLine(lines[0])
    const row = parseCsvLine(lines[1])
    expect(row[header.indexOf('label_note')]).toBe(model.label_note)
    expect(lines[1]).toContain('"Labels are outputs of the ""PAM50"" algorithm (Parker method), not clinical truth."')
  })

  it('leaves the subtype cell empty for an uncertain result', () => {
    const csv = buildResultCsv(uncertain, model, now).trimEnd().split('\n')
    const header = parseCsvLine(csv[0])
    const row = parseCsvLine(csv[1])
    expect(row[header.indexOf('subtype')]).toBe('')
    expect(row[header.indexOf('uncertain')]).toBe('true')
  })
})

describe('resultFileName', () => {
  it('is pam50-result-YYYYMMDD with the extension', () => {
    expect(resultFileName('json', now)).toBe('pam50-result-20261220.json')
    expect(resultFileName('csv', now)).toBe('pam50-result-20261220.csv')
  })

  it('pads a one-digit month and day', () => {
    expect(resultFileName('json', new Date(2027, 0, 5))).toBe('pam50-result-20270105.json')
  })
})
