import { confidenceBand } from './confidence'
import { cell, DISCLAIMER } from './download'
import type { BatchResponse, ModelInfo, PredictResponse } from './types'

export const MAX_SAMPLES = 200

// digits with optional sign, decimal point and exponent (same rule as csv.ts)
const NUMBER = /^[+-]?(\d+\.?\d*|\.\d+)([eE][+-]?\d+)?$/

export interface BatchRow {
  name: string
  values: Record<string, number> | null // null: blocked
  problem: string | null
}

export type BatchParse =
  | { ok: true; rows: BatchRow[]; extra: string[] }
  | { ok: false; error: string }

export interface BatchEntry {
  name: string
  values: Record<string, number> | null
  result: PredictResponse | null
  problem: string | null
}

function splitLine(line: string, delimiter: string): string[] {
  return line.split(delimiter).map((c) => c.trim().replace(/^"(.*)"$/, '$1').trim())
}

function tidy(text: string): { header: string[]; body: string[][] } | null {
  const lines = text
    .replace(/^\uFEFF/, '')
    .split(/\r?\n/)
    .filter((line) => line.trim() !== '')
  if (lines.length === 0) return null
  const delimiter = lines[0].includes(',') ? ',' : '\t'
  const rows = lines.map((line) => splitLine(line, delimiter))
  return { header: rows[0], body: rows.slice(1) }
}

// A file is a batch when it is in the wide layout (one column per gene) and has 2 or more data rows.
export function looksLikeBatch(text: string): boolean {
  const t = tidy(text)
  if (!t) return false
  const isLong =
    t.header.length === 2 && t.header[0].toLowerCase() === 'gene' && t.header[1].toLowerCase() === 'value'
  return !isLong && t.body.length >= 2
}

function listGenes(genes: string[]): string {
  return genes.length <= 5 ? genes.join(', ') : `${genes.slice(0, 5).join(', ')} and ${genes.length - 5} more`
}

export function parseBatch(text: string, genes: string[]): BatchParse {
  const t = tidy(text)
  if (!t) return { ok: false, error: 'The file is empty.' }
  const { header, body } = t
  if (body.length === 0) return { ok: false, error: 'The file has a header but no data rows.' }
  if (body.length > MAX_SAMPLES) {
    return {
      ok: false,
      error: `The file has ${body.length} samples. At most ${MAX_SAMPLES} samples can be analysed at once.`,
    }
  }

  const canonical = new Map(genes.map((g) => [g.toLowerCase(), g]))
  // a first column that is not a gene holds the sample names
  const hasNames = !canonical.has(header[0].toLowerCase())
  const geneColumns: [number, string][] = []
  const extra: string[] = []
  const seen = new Set<string>()
  header.forEach((name, i) => {
    if (hasNames && i === 0) return
    const gene = canonical.get(name.toLowerCase())
    if (!gene) extra.push(name)
    else if (seen.has(gene)) geneColumns.push([i, gene]) // reported below
    else {
      seen.add(gene)
      geneColumns.push([i, gene])
    }
  })
  const counts = new Map<string, number>()
  for (const [, g] of geneColumns) counts.set(g, (counts.get(g) ?? 0) + 1)
  for (const [g, n] of counts) {
    if (n > 1) return { ok: false, error: `Gene ${g} appears more than once.` }
  }

  const rows: BatchRow[] = body.map((cells, r) => {
    const name = (hasNames ? cells[0] : '') || `Sample ${r + 1}`
    const blocked = (problem: string): BatchRow => ({ name, values: null, problem })
    if (cells.length !== header.length) {
      return blocked(`The row has ${cells.length} values but the header has ${header.length} columns.`)
    }
    const missing = genes.filter((g) => !seen.has(g))
    if (missing.length > 0) return blocked(`Missing genes: ${listGenes(missing)}.`)
    const values: Record<string, number> = {}
    for (const [i, gene] of geneColumns) {
      if (!NUMBER.test(cells[i])) {
        return blocked(`The value for ${gene} is not a number: "${cells[i]}".`)
      }
      values[gene] = Number(cells[i])
    }
    return { name, values, problem: null }
  })
  return { ok: true, rows, extra }
}

// Puts the server's answers back next to the rows that were sent (blocked rows were not sent).
export function mergeBatch(rows: BatchRow[], response: BatchResponse): BatchEntry[] {
  let next = 0
  return rows.map((row) => {
    if (!row.values) return { ...row, result: null }
    const answer = response.results[next++]
    if (!answer || !answer.ok) {
      return { ...row, values: null, result: null, problem: answer?.ok === false ? answer.error : 'No answer from the server.' }
    }
    return { ...row, result: answer.result }
  })
}

export function entryLabel(e: BatchEntry): { result: string; confidence: string } {
  if (!e.result) return { result: 'Blocked', confidence: '' }
  const top = Math.max(...Object.values(e.result.probabilities))
  const band = confidenceBand(top, e.result.uncertain)
  const confidence = band === 'high' ? 'High' : band === 'moderate' ? 'Moderate' : 'Uncertain'
  return { result: e.result.uncertain ? 'Uncertain' : e.result.subtype, confidence }
}

export function buildBatchCsv(entries: BatchEntry[], model: ModelInfo, now: Date): string {
  const names = model.classes
  const header = [
    'sample',
    'subtype',
    'uncertain',
    'confidence',
    ...names.map((n) => `probability_${n}`),
    'problem',
    'model_version',
    'input_scale',
    'timestamp',
    'disclaimer',
  ]
  const lines = entries.map((e) => {
    const r = e.result
    return [
      e.name,
      r && !r.uncertain ? r.subtype : '',
      r ? String(r.uncertain) : '',
      r ? entryLabel(e).confidence : '',
      ...names.map((n) => (r ? String(r.probabilities[n]) : '')),
      e.problem ?? '',
      model.version,
      model.input_scale,
      now.toISOString(),
      DISCLAIMER,
    ]
  })
  return [header, ...lines].map((row) => row.map(cell).join(',')).join('\n') + '\n'
}
