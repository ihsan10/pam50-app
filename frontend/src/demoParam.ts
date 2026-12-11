export const DEMOS = [
  { key: 'basal', label: 'Basal' },
  { key: 'luma', label: 'LumA' },
  { key: 'her2', label: 'Her2' },
]

// Reads ?demo=<key> from a query string. Returns the key only if it is a known demo.
export function readDemoParam(search: string): string | null {
  const key = new URLSearchParams(search).get('demo')
  return DEMOS.some((d) => d.key === key) ? key : null
}
