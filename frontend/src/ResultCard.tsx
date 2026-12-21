import { useEffect, useRef } from 'react'
import { confidenceBand } from './confidence'
import type { ModelInfo, PredictResponse } from './types'

// Colour-blind-safe palette (Okabe-Ito). Colour is never the only cue: every bar
// also has its name and its value written out.
const COLOURS: Record<string, string> = {
  Basal: '#D55E00',
  Her2: '#CC79A7',
  LumA: '#0072B2',
  LumB: '#56B4E9',
  Normal: '#009E73',
}

const BAND_TEXT = {
  high: 'High: the top probability is 0.90 or more.',
  moderate: 'Moderate: read with care. Probabilities in this range tend to be over-confident.',
  uncertain: 'Uncertain: the model is not confident enough to name a subtype.',
}

interface Props {
  result: PredictResponse
  model: ModelInfo
}

function ResultCard({ result, model }: Props) {
  const entries = Object.entries(result.probabilities).sort((a, b) => b[1] - a[1])
  const topProbability = entries[0][1]
  const band = confidenceBand(topProbability, result.uncertain)
  const cutoff = model.uncertain_below.toFixed(2)

  // a new result moves focus to its heading, so a keyboard or screen-reader user lands on it
  const headingRef = useRef<HTMLHeadingElement>(null)
  useEffect(() => {
    headingRef.current?.focus()
  }, [result])

  return (
    <section className={band === 'uncertain' ? 'result summary uncertain' : 'result summary'}>
      {band === 'uncertain' ? (
        <>
          <h2 tabIndex={-1} ref={headingRef}>
            Uncertain: the model is not confident enough
          </h2>
          <p>
            The highest probability is {topProbability.toFixed(3)}, below the cut-off of {cutoff}.
            No subtype is reported. The probabilities are shown below for reference.
          </p>
        </>
      ) : (
        <>
          <h2 tabIndex={-1} ref={headingRef}>
            {result.subtype}
          </h2>
          <p>
            <strong>Confidence: {band === 'high' ? 'High' : 'Moderate'}.</strong> {BAND_TEXT[band]}
          </p>
          {result.subtype === 'Normal' && (
            <p>Normal-like is the model&apos;s least reliable call.</p>
          )}
        </>
      )}

      <h3>Model probability for each subtype</h3>
      <ul className="bars">
        {entries.map(([name, p]) => (
          <li key={name}>
            <span className="bar-name">{name}</span>
            <span className="bar-track" aria-hidden="true">
              <span
                className="bar-fill"
                style={{ width: `${(p * 100).toFixed(1)}%`, background: COLOURS[name] ?? '#777' }}
              />
            </span>
            <span className="bar-value">{p.toFixed(3)}</span>
          </li>
        ))}
      </ul>

      <p className="note">{model.label_note}</p>
    </section>
  )
}

export default ResultCard