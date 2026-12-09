export type Band = 'high' | 'moderate' | 'uncertain'

// Top probability at or above this is called "High" confidence.
export const HIGH_FROM = 0.9

// "uncertain" comes from the API, which compares against the threshold in meta.json.
export function confidenceBand(topProbability: number, uncertain: boolean): Band {
  if (uncertain) return 'uncertain'
  return topProbability >= HIGH_FROM ? 'high' : 'moderate'
}