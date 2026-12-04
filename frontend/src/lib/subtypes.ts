// Okabe-Ito colour-blind-safe palette. Colour is never the only cue: names are always printed.
export const SUBTYPES: Record<string, { name: string; short: string; color: string; ink: string }> = {
  Basal: { name: 'Basal-like', short: 'Basal', color: '#D55E00', ink: '#fff' },
  Her2: { name: 'HER2-enriched', short: 'HER2', color: '#CC79A7', ink: '#1b1a17' },
  LumA: { name: 'Luminal A', short: 'LumA', color: '#0072B2', ink: '#fff' },
  LumB: { name: 'Luminal B', short: 'LumB', color: '#56B4E9', ink: '#1b1a17' },
  Normal: { name: 'Normal-like', short: 'Normal', color: '#009E73', ink: '#fff' },
}
export const subtype = (k: string) => SUBTYPES[k] ?? { name: k, short: k, color: '#888', ink: '#fff' }
export const pct = (x: number, d = 0) => `${(x * 100).toFixed(d)}%`
