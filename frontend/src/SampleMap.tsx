import { COLOURS } from './colours'
import { HEIGHT, mapData, SHAPES, WIDTH } from './mapData'
import type { Shape } from './mapData'
import type { ProjectResponse } from './types'

interface Props {
  map: ProjectResponse
}

const PATHS: Record<Exclude<Shape, 'circle' | 'cross'>, string> = {
  square: 'M-4 -4h8v8h-8z',
  triangle: 'M0 -5L5 4H-5z',
  diamond: 'M0 -5.5L5.5 0L0 5.5L-5.5 0z',
}

function Marker({ name, x, y }: { name: string; x: number; y: number }) {
  const shape = SHAPES[name] ?? 'circle'
  const colour = COLOURS[name] ?? '#777'
  const transform = `translate(${x.toFixed(1)} ${y.toFixed(1)})`
  if (shape === 'circle') return <circle transform={transform} r="4" fill={colour} />
  if (shape === 'cross') {
    return <path transform={transform} d="M-4 -4L4 4M-4 4L4 -4" stroke={colour} strokeWidth="2.5" />
  }
  return <path transform={transform} d={PATHS[shape]} fill={colour} />
}

// The new sample: a black ring and dot, unlike any reference marker.
function SampleMarker({ x, y }: { x: number; y: number }) {
  return (
    <g className="map-sample" transform={`translate(${x.toFixed(1)} ${y.toFixed(1)})`}>
      <circle r="11" fill="none" stroke="#fff" strokeWidth="7" />
      <circle r="11" fill="none" stroke="#000" strokeWidth="3" />
      <circle r="4" fill="#000" />
    </g>
  )
}

function SampleMap({ map }: Props) {
  const data = mapData(map)
  const [first, second] = map.explained.map((share) => Math.round(share * 100))

  return (
    <section className="result sample-map no-print">
      <h2>Map: where your sample sits</h2>
      <svg
        viewBox={`0 0 ${WIDTH} ${HEIGHT}`}
        role="img"
        aria-label={`Scatter plot of ${data.points.length} reference patients by subtype, with your sample marked.`}
      >
        <g opacity="0.7">
          {data.points.map((p, i) => (
            <Marker key={i} name={p.name} x={p.x} y={p.y} />
          ))}
        </g>
        <SampleMarker x={data.sample.x} y={data.sample.y} />
      </svg>

      <ul className="map-legend">
        <li>
          <svg viewBox="-15 -15 30 30" aria-hidden="true">
            <SampleMarker x={0} y={0} />
          </svg>
          Your sample
        </li>
        {map.classes.map((name) => (
          <li key={name}>
            <svg viewBox="-8 -8 16 16" aria-hidden="true">
              <Marker name={name} x={0} y={0} />
            </svg>
            {name}
          </li>
        ))}
      </ul>

      <p className="note">
        This is an overview, not how the model decides. It squeezes 50 genes into two directions
        chosen to pull the subtypes apart (LDA), so the groups look more separate here than a
        view chosen without the labels would show. Left to right holds {first}% of the separation
        between subtypes, bottom to top {second}%. The model uses all 50 genes.
      </p>
    </section>
  )
}

export default SampleMap
