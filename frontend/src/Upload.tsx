import { useState } from 'react'
import type { ChangeEvent } from 'react'
import { ApiError, predict } from './api'
import { parseSample } from './csv'
import type { ParseResult } from './csv'
import type { PredictResponse } from './types'

const MAX_BYTES = 5 * 1024 * 1024

interface Props {
  genes: string[]
  onResult: (result: PredictResponse) => void
}

function Upload({ genes, onResult }: Props) {
  const [fileName, setFileName] = useState('')
  const [parsed, setParsed] = useState<ParseResult | null>(null)
  const [running, setRunning] = useState(false)
  const [apiError, setApiError] = useState('')

  async function onFile(e: ChangeEvent<HTMLInputElement>) {
    const file = e.target.files?.[0]
    if (!file) return
    setApiError('')
    setFileName(file.name)
    if (file.size > MAX_BYTES) {
      setParsed({ ok: false, error: 'The file is larger than 5 MB.' })
      return
    }
    setParsed(parseSample(await file.text(), genes))
  }

  async function run() {
    if (!parsed || !parsed.ok) return
    setRunning(true)
    setApiError('')
    try {
      onResult(await predict(parsed.values))
    } catch (e) {
      setApiError(e instanceof ApiError ? e.message : 'Something unexpected went wrong.')
    } finally {
      setRunning(false)
    }
  }

  const canRun = parsed !== null && parsed.ok && parsed.missing.length === 0

  return (
    <section>
      <h2>Add your data</h2>
      <p>
        Upload a .csv file with <strong>one sample</strong> on the log2(FPKM+0.1) scale. Either one
        header row of gene names and one row of values, or two columns named gene and value.
      </p>
      <input type="file" accept=".csv,.tsv,.txt" onChange={onFile} />

      {parsed && !parsed.ok && (
        <p className="error" role="alert">
          {parsed.error}
        </p>
      )}

      {parsed && parsed.ok && (
        <div>
          <p>
            {fileName}: {parsed.found} of {genes.length} model genes found ({parsed.layout} layout).
          </p>
          {parsed.missing.length > 0 && (
            <p className="error" role="alert">
              Missing genes: {parsed.missing.join(', ')}
            </p>
          )}
          {parsed.extra.length > 0 && (
            <p>{parsed.extra.length} other column(s) in the file will be ignored.</p>
          )}
        </div>
      )}

      <button onClick={run} disabled={!canRun || running}>
        {running ? 'Analysing...' : 'Run analysis'}
      </button>

      {apiError && (
        <p className="error" role="alert">
          {apiError}
        </p>
      )}
    </section>
  )
}

export default Upload