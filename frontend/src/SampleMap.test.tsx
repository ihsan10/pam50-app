import { renderToStaticMarkup } from 'react-dom/server'
import { describe, expect, it } from 'vitest'
import SampleMap from './SampleMap'

const out = renderToStaticMarkup(
  <SampleMap
    map={{
      classes: ['Basal', 'LumA'],
      points: [
        [0, 0, 0],
        [2, 1, 1],
      ],
      sample: { x: 1, y: 1 },
      explained: [0.31, 0.12],
    }}
  />,
)

describe('SampleMap', () => {
  it('marks the sample and names every subtype in the legend', () => {
    expect(out).toContain('class="map-sample"')
    expect(out).toContain('Your sample')
    expect(out).toContain('Basal</li>')
    expect(out).toContain('LumA</li>')
  })

  it('says it is an overview and not how the model decides', () => {
    expect(out).toContain('This is an overview, not how the model decides.')
    expect(out).toContain('31%')
    expect(out).toContain('12%')
  })

  it('describes the picture for screen readers and stays off the printed page', () => {
    expect(out).toContain('2 reference patients')
    expect(out).toContain('no-print')
  })
})
