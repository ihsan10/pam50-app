import type { ProjectResponse } from './types'

export const WIDTH = 600
export const HEIGHT = 420
const PAD = 24

export type Shape = 'circle' | 'square' | 'triangle' | 'diamond' | 'cross'

// Colour is never the only cue: each subtype also has its own marker shape.
export const SHAPES: Record<string, Shape> = {
  Basal: 'square',
  Her2: 'triangle',
  LumA: 'circle',
  LumB: 'diamond',
  Normal: 'cross',
}

export interface MapData {
  points: { x: number; y: number; name: string }[]
  sample: { x: number; y: number }
}

// Turns map coordinates into drawing coordinates. Both axes use the same step, so distances
// are not stretched, and the sample is inside the frame even when it is far from everyone.
export function mapData(map: ProjectResponse): MapData {
  const xs = [...map.points.map((p) => p[0]), map.sample.x]
  const ys = [...map.points.map((p) => p[1]), map.sample.y]
  const [minX, maxX] = [Math.min(...xs), Math.max(...xs)]
  const [minY, maxY] = [Math.min(...ys), Math.max(...ys)]
  const step = Math.min(
    (WIDTH - 2 * PAD) / (maxX - minX || 1),
    (HEIGHT - 2 * PAD) / (maxY - minY || 1),
  )
  // SVG counts y downwards, so it is flipped
  const at = (x: number, y: number) => ({
    x: WIDTH / 2 + (x - (minX + maxX) / 2) * step,
    y: HEIGHT / 2 - (y - (minY + maxY) / 2) * step,
  })
  return {
    points: map.points.map(([x, y, k]) => ({ ...at(x, y), name: map.classes[k] })),
    sample: at(map.sample.x, map.sample.y),
  }
}
