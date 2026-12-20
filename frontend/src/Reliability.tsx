import { confidenceBand, HIGH_FROM } from './confidence'
import type { Band } from './confidence'
import type { ModelInfo, PredictResponse } from './types'

interface Props {
  result: PredictResponse
  model: ModelInfo
}

const NAMES: Record<Band, string> = { high: 'High', moderate: 'Moderate', uncertain: 'Uncertain' }

// "about 93 out of every 100" reads more easily than 0.931 for people without statistics
function outOfHundred(share: number): number {
  return Math.round(share * 100)
}

function Reliability({ result, model }: Props) {
  const topProbability = Math.max(...Object.values(result.probabilities))
  const band = confidenceBand(topProbability, result.uncertain)
  const low = model.uncertain_below.toFixed(2)
  const high = HIGH_FROM.toFixed(2)
  const recall = result.uncertain ? undefined : model.metrics.per_subtype_recall[result.subtype]

  const bands: { band: Band; text: string }[] = [
    {
      band: 'high',
      text: `The top probability is ${high} or more. The model is clear about this sample.`,
    },
    {
      band: 'moderate',
      text: `The top probability is between ${low} and ${high}. The model leans one way, but read the result with care.`,
    },
    {
      band: 'uncertain',
      text: `The top probability is below ${low}. The model is not sure enough, so the app names no subtype.`,
    },
  ]

  return (
    <section className="result reliability">
      <h2>Reliability: how far to trust this result</h2>

      <h3>What the confidence bands mean</h3>
      <ul className="bands">
        {bands.map((b) => (
          <li key={b.band} className={b.band === band ? 'current' : undefined}>
            <strong>{NAMES[b.band]}.</strong> {b.text}
            {b.band === band && <strong> This is your result.</strong>}
          </li>
        ))}
      </ul>

      {recall !== undefined && (
        <>
          <h3>How often the model agrees on {result.subtype}</h3>
          <p>
            The model was tested on patients it had never seen. Among the test patients whom the
            PAM50 algorithm labelled {result.subtype}, the model gave the same label to about{' '}
            {outOfHundred(recall)} out of every 100.
          </p>
        </>
      )}
      {recall !== undefined && result.subtype === 'Normal' && (
        <p>Normal is the weakest of the model&apos;s calls, and some tumours it calls Normal are not.</p>
      )}

      <h3>A note about middle probabilities</h3>
      <p>
        Between the Uncertain cut-off and the High line, the model tends to sound more sure than it
        deserves. A probability is a score, not the chance that the answer is right. Treat a
        Moderate result as a lead to check, not as a finding.
      </p>

      <p className="note">
        The labels come from the PAM50 algorithm, so this is agreement with that algorithm, not a
        diagnosis. Research use only.
      </p>
    </section>
  )
}

export default Reliability
