import { barPercent, signed } from './evidenceBars'
import type { ExplainResponse } from './types'

interface Props {
  evidence: ExplainResponse
}

// Which genes moved the model's score for the called subtype. Toward = arrow right and a bar
// to the right of the centre line; away = arrow left and a bar to the left. Colour is never the only cue.
function Evidence({ evidence }: Props) {
  const { subtype, genes } = evidence
  const largest = Math.max(0, ...genes.map((g) => Math.abs(g.contribution)))

  return (
    <section className="result evidence">
      <h2>Evidence: genes that pushed the call</h2>
      <p>
        These are the {genes.length} genes whose levels moved the model&apos;s score for{' '}
        <strong>{subtype}</strong> the most. An arrow pointing right (→) means the gene pushed
        toward {subtype}; an arrow pointing left (←) means it pushed away from {subtype}.
      </p>
      <ul className="pushes">
        {genes.map((g) => {
          const toward = g.contribution >= 0
          const fill = <span className="push-fill" style={{ width: `${barPercent(g.contribution, largest)}%` }} />
          return (
            <li key={g.gene} className={toward ? 'toward' : 'away'}>
              <span className="push-gene">{g.gene}</span>
              <span className="push-track" aria-hidden="true">
                <span className="push-half push-half-away">{!toward && fill}</span>
                <span className="push-half push-half-toward">{toward && fill}</span>
              </span>
              <span className="push-text">
                {toward ? '→ toward' : '← away from'} {subtype} ({signed(g.contribution)}). Value{' '}
                {g.value.toFixed(2)}, training mean {g.training_mean.toFixed(2)}.
              </span>
            </li>
          )
        })}
      </ul>
      <p className="note">
        These are patterns the model uses, not causes. A gene pushing toward a subtype only means
        its level, compared with the training average, raised the model&apos;s score for it.
      </p>
    </section>
  )
}

export default Evidence
