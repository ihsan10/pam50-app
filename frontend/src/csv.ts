export type ParseResult =
  | {
      ok: true
      layout: 'wide' | 'long'
      values: Record<string, number>
      found: number
      missing: string[]
      extra: string[]
    }
  | { ok: false; error: string }

// digits with optional sign, decimal point and exponent; rejects "Infinity", "NaN", "0x10"
const NUMBER = /^[+-]?(\d+\.?\d*|\.\d+)([eE][+-]?\d+)?$/

function splitLine(line: string, delimiter: string): string[] {
  return line.split(delimiter).map((cell) => cell.trim().replace(/^"(.*)"$/, '$1').trim())
}

export function parseSample(text: string, genes: string[]): ParseResult {
  const lines = text
    .replace(/^\uFEFF/, '')
    .split(/\r?\n/)
    .filter((line) => line.trim() !== '')
  if (lines.length === 0) return { ok: false, error: 'The file is empty.' }

  const delimiter = lines[0].includes(',') ? ',' : '\t'
  const rows = lines.map((line) => splitLine(line, delimiter))
  const header = rows[0]
  const body = rows.slice(1)

  // gene names are matched ignoring case, but we always report the model's own spelling
  const canonical = new Map(genes.map((g) => [g.toLowerCase(), g]))

  const isLong =
    header.length === 2 && header[0].toLowerCase() === 'gene' && header[1].toLowerCase() === 'value'

  const pairs: [string, string][] = []
  if (isLong) {
    if (body.length === 0) return { ok: false, error: 'The file has a header but no data rows.' }
    for (const row of body) {
      if (row.length !== 2) {
        return { ok: false, error: `Each row must have 2 columns (gene,value). Found: "${row.join(',')}"` }
      }
      pairs.push([row[0], row[1]])
    }
  } else {
    if (body.length === 0) {
      return { ok: false, error: 'The file has a header but no data row. Add one row of values.' }
    }
    if (body.length > 1) {
      return { ok: false, error: 'The file has more than one data row. One sample per file for now.' }
    }
    if (body[0].length !== header.length) {
      return {
        ok: false,
        error: `The data row has ${body[0].length} values but the header has ${header.length} columns.`,
      }
    }
    header.forEach((name, i) => pairs.push([name, body[0][i]]))
  }

  const values: Record<string, number> = {}
  const extra: string[] = []
  for (const [name, raw] of pairs) {
    const gene = canonical.get(name.toLowerCase())
    if (!gene) {
      extra.push(name)
      continue
    }
    if (gene in values) return { ok: false, error: `Gene ${gene} appears more than once.` }
    if (!NUMBER.test(raw)) {
      return { ok: false, error: `The value for ${gene} is not a number: "${raw}".` }
    }
    values[gene] = Number(raw)
  }

  const missing = genes.filter((g) => !(g in values))
  return {
    ok: true,
    layout: isLong ? 'long' : 'wide',
    values,
    found: Object.keys(values).length,
    missing,
    extra,
  }
}