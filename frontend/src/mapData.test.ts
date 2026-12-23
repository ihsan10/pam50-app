import { describe, expect, it } from 'vitest'
import { HEIGHT, mapData, WIDTH } from './mapData'
import type { ProjectResponse } from './types'

const map: ProjectResponse = {
  classes: ['Basal', 'LumA'],
  points: [
    [0, 0, 0],
    [2, 1, 1],
  ],
  sample: { x: 10, y: -3 },
  explained: [0.3, 0.2],
}

describe('mapData', () => {
  const data = mapData(map)

  it('names each point from its class index', () => {
    expect(data.points.map((p) => p.name)).toEqual(['Basal', 'LumA'])
  })

  it('keeps a far-away sample inside the frame', () => {
    for (const p of [...data.points, data.sample]) {
      expect(p.x).toBeGreaterThanOrEqual(0)
      expect(p.x).toBeLessThanOrEqual(WIDTH)
      expect(p.y).toBeGreaterThanOrEqual(0)
      expect(p.y).toBeLessThanOrEqual(HEIGHT)
    }
  })

  it('uses the same step on both axes and draws up as up', () => {
    const [a, b] = data.points
    expect((b.x - a.x) / 2).toBeCloseTo(a.y - b.y)
  })

  it('does not divide by zero when everything sits on one spot', () => {
    const one = mapData({ ...map, points: [[1, 1, 0]], sample: { x: 1, y: 1 } })
    expect(one.sample).toEqual({ x: WIDTH / 2, y: HEIGHT / 2 })
  })
})
