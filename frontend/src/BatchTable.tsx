import { buildBatchCsv, entryLabel } from './batch'
import type { BatchEntry } from './batch'
import { resultFileName } from './download'
import { saveFile } from './saveFile'
import type { ModelInfo } from './types'

interface Props {
  entries: BatchEntry[]
  model: ModelInfo
  selected: number | null
  onSelect: (index: number) => void
}

function BatchTable({ entries, model, selected, onSelect }: Props) {
  const blocked = entries.filter((e) => !e.result).length

  function downloadAll() {
    const now = new Date()
    saveFile(resultFileName('csv', now), buildBatchCsv(entries, model, now), 'text/csv')
  }

  return (
    <section className="result batch no-print">
      <h2>Overview of {entries.length} samples</h2>
      <p>
        {entries.length - blocked} analysed, {blocked} blocked. Choose a sample name to see its full
        result below.
      </p>
      <table>
        <thead>
          <tr>
            <th scope="col">Sample</th>
            <th scope="col">Result</th>
            <th scope="col">Confidence</th>
            <th scope="col">Problem</th>
          </tr>
        </thead>
        <tbody>
          {entries.map((e, i) => {
            const label = entryLabel(e)
            return (
              <tr key={i} className={selected === i ? 'selected' : undefined}>
                <th scope="row">
                  {e.result ? (
                    <button
                      className="link-button"
                      onClick={() => onSelect(i)}
                      aria-pressed={selected === i}
                    >
                      {e.name}
                    </button>
                  ) : (
                    e.name
                  )}
                </th>
                <td>{label.result}</td>
                <td>{label.confidence}</td>
                <td>{e.problem}</td>
              </tr>
            )
          })}
        </tbody>
      </table>
      <p className="actions">
        <button onClick={downloadAll}>Download all results (CSV)</button>
      </p>
    </section>
  )
}

export default BatchTable
