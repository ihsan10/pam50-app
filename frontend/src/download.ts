import type { ModelInfo, PredictResponse } from './types'

export const DISCLAIMER = 'Research use only. Agreement with the PAM50 algorithm, not a diagnosis.'

export interface ResultExport {
  subtype: string | null
  probabilities: Record<string, number>
  uncertain: boolean
  model_version: string
  input_scale: string
  timestamp: string
  label_note: string
  disclaimer: string
}

// The same rule as the result card: an uncertain result names no subtype, so neither does the file.
export function buildResultJson(result: PredictResponse, model: ModelInfo, now: Date): ResultExport {
  return {
    subtype: result.uncertain ? null : result.subtype,
    probabilities: result.probabilities,
    uncertain: result.uncertain,
    model_version: model.version,
    input_scale: model.input_scale,
    timestamp: now.toISOString(),
    label_note: model.label_note,
    disclaimer: DISCLAIMER,
  }
}

// A cell that contains a comma, a quote or a line break is wrapped in quotes, and its quotes are doubled.
export function cell(value: string): string {
  return /[",\r\n]/.test(value) ? `"${value.replace(/"/g, '""')}"` : value
}

// The same content as the JSON, flattened to one row: a header line and a data line.
export function buildResultCsv(result: PredictResponse, model: ModelInfo, now: Date): string {
  const data = buildResultJson(result, model, now)
  const names = Object.keys(data.probabilities)
  const header = [
    'subtype',
    'uncertain',
    'model_version',
    'input_scale',
    'timestamp',
    'label_note',
    'disclaimer',
    ...names.map((n) => `probability_${n}`),
  ]
  const row = [
    data.subtype ?? '',
    String(data.uncertain),
    data.model_version,
    data.input_scale,
    data.timestamp,
    data.label_note,
    data.disclaimer,
    ...names.map((n) => String(data.probabilities[n])),
  ]
  return `${header.map(cell).join(',')}\n${row.map(cell).join(',')}\n`
}

// pam50-result-YYYYMMDD.json or .csv, using the date on the user's own clock.
export function resultFileName(extension: 'json' | 'csv', now: Date): string {
  const pad = (n: number) => String(n).padStart(2, '0')
  return `pam50-result-${now.getFullYear()}${pad(now.getMonth() + 1)}${pad(now.getDate())}.${extension}`
}
