import Papa from 'papaparse'
import type { CellValue, Sample } from '../types'

export const ALIASES: Record<string, string> = { KNTC2: 'NDC80', ORC6L: 'ORC6' }
export const MAX_SAMPLES = 1000
export const MAX_FILE_MB = 200

export const canon = (s: string) => {
  const u = s.trim().replace(/^"+|"+$/g, '').toUpperCase()
  return ALIASES[u] ?? u
}

export interface ParseResult {
  samples: Sample[]
  layout: 'samples-as-rows' | 'genes-as-rows'
  genesFound: number
  ignoredGenes: number
  warnings: string[]
}

const toCell = (v: string | undefined): CellValue => {
  if (v === undefined) return null
  const t = v.trim()
  if (t === '') return null
  const n = Number(t)
  return Number.isNaN(n) ? t : n // non-numeric text is kept so the server can report it
}

/** Row-by-row parser. Keeps only the model genes, so large files never leave the browser in full. */
export class RowParser {
  private header: string[] | null = null
  private layout: ParseResult['layout'] | null = null
  private colGene = new Map<number, string>()
  private samples: Sample[] = []
  private byCol = new Map<number, Sample>()
  private seen = new Set<string>()
  private ignored = 0
  private warnings: string[] = []
  private capped = false
  private dupes = new Set<string>()

  constructor(private geneSet: Set<string>, private max = MAX_SAMPLES) {}

  push(row: string[]) {
    if (!this.header) { this.start(row); return }
    if (this.layout === 'samples-as-rows') {
      if (this.samples.length >= this.max) { this.capped = true; return }
      const id = (row[0] ?? '').trim() || `row-${this.samples.length + 1}`
      const genes: Record<string, CellValue> = {}
      this.colGene.forEach((g, i) => { genes[g] = toCell(row[i]) })
      this.samples.push({ id, genes })
    } else {
      const g = canon(row[0] ?? '')
      if (!this.geneSet.has(g)) { this.ignored++; return }
      if (this.seen.has(g)) { this.dupes.add(g); return }
      this.seen.add(g)
      this.byCol.forEach((s, i) => { s.genes[g] = toCell(row[i]) })
    }
  }

  private start(row: string[]) {
    this.header = row
    const hits = row.slice(1).filter(c => this.geneSet.has(canon(c))).length
    if (hits >= 10) {
      this.layout = 'samples-as-rows'
      row.forEach((c, i) => {
        if (i === 0) return
        const g = canon(c)
        if (!this.geneSet.has(g)) { this.ignored++; return }
        if (this.seen.has(g)) { this.dupes.add(g); return }
        this.seen.add(g); this.colGene.set(i, g)
      })
    } else {
      this.layout = 'genes-as-rows'
      const cols = row.slice(1)
      if (cols.length > this.max) { this.capped = true }
      cols.slice(0, this.max).forEach((name, k) => {
        const s: Sample = { id: name.trim() || `sample-${k + 1}`, genes: {} }
        this.samples.push(s); this.byCol.set(k + 1, s)
      })
    }
  }

  finish(): ParseResult {
    if (!this.layout || this.seen.size === 0) {
      throw new Error('No PAM50 genes were found. Put gene symbols in the header row (one row per sample) or in the first column (one column per sample).')
    }
    if (this.capped) this.warnings.push(`Only the first ${this.max.toLocaleString()} samples were loaded.`)
    if (this.dupes.size) this.warnings.push(`Duplicate columns ignored (first one kept): ${[...this.dupes].join(', ')}.`)
    if (this.samples.length === 0) throw new Error('The file has a header but no samples.')
    return { samples: this.samples, layout: this.layout, genesFound: this.seen.size, ignoredGenes: this.ignored, warnings: this.warnings }
  }
}

export function parseText(text: string, genes: string[]): ParseResult {
  const p = new RowParser(new Set(genes))
  const r = Papa.parse<string[]>(text, { skipEmptyLines: true })
  r.data.forEach(row => p.push(row))
  return p.finish()
}

export function parseFile(file: File, genes: string[]): Promise<ParseResult> {
  return new Promise((resolve, reject) => {
    if (file.size > MAX_FILE_MB * 1024 * 1024) { reject(new Error(`This file is larger than ${MAX_FILE_MB} MB.`)); return }
    const p = new RowParser(new Set(genes))
    Papa.parse<string[]>(file, {
      skipEmptyLines: true,
      worker: true,
      step: r => p.push(r.data),
      complete: () => { try { resolve(p.finish()) } catch (e) { reject(e) } },
      error: e => reject(new Error(e.message)),
    })
  })
}

export const templateCsv = (genes: string[]) =>
  `sample_id,${genes.join(',')}\nexample-1,${genes.map(() => '').join(',')}\n`

export function download(name: string, text: string, type = 'text/csv') {
  const url = URL.createObjectURL(new Blob([text], { type }))
  const a = document.createElement('a'); a.href = url; a.download = name; a.click(); URL.revokeObjectURL(url)
}
