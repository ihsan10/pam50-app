import { buildResultCsv, buildResultJson, resultFileName } from './download'
import { saveFile } from './saveFile'
import type { ModelInfo, PredictResponse } from './types'

interface Props {
  result: PredictResponse
  model: ModelInfo
}

function Downloads({ result, model }: Props) {
  function downloadJson() {
    const now = new Date()
    saveFile(
      resultFileName('json', now),
      `${JSON.stringify(buildResultJson(result, model, now), null, 2)}\n`,
      'application/json',
    )
  }

  function downloadCsv() {
    const now = new Date()
    saveFile(resultFileName('csv', now), buildResultCsv(result, model, now), 'text/csv')
  }

  return (
    <section className="result downloads no-print">
      <h2>Downloads</h2>
      <p>
        Keep this result. The files are made in your browser, and they include the model version
        and the research-use disclaimer.
      </p>
      <p className="actions">
        <button onClick={downloadJson}>Download JSON</button>{' '}
        <button onClick={downloadCsv}>Download CSV</button>{' '}
        <button onClick={() => window.print()}>Print / save as PDF</button>
      </p>
    </section>
  )
}

export default Downloads
