import { useEffect, useRef, useState } from 'react'
import type { ChangeEvent } from 'react'
import { explain, getDemo, predict } from './api'
import { DEMOS } from './demoParam'
import { parseSample } from './csv'
import type { ParseResult } from './csv'
import ErrorNotice from './ErrorNotice'
import { describeError } from './errors'
import type { ErrorView } from './errors'
import type { ExplainResponse, PredictResponse } from './types'

const MAX_BYTES = 5 * 1024 * 1024

interface Props {
  genes: string[]
  onResult: (result: PredictResponse, evidence: ExplainResponse | null) => void
  autoDemo?: string | null
}

function Upload({ genes, onResult, autoDemo = null }: Props) {
  const [fileName, setFileName] = useState('')
  const [parsed, setParsed] = useState<ParseResult | null>(null)
  const [running, setRunning] = useState(false)
  const [slow, setSlow] = useState(false)
  const [error, setError] = useState<ErrorView | null>(null)

  async function onFile(e: ChangeEvent<HTMLInputElement>) {
    const file = e.target.files?.[0]
    if (!file) return
    setError(null)
    setFileName(file.name)
    if (file.size > MAX_BYTES) {
      setParsed({ ok: false, error: 'The file is larger than 5 MB.' })
      return
    }
    setParsed(parseSample(await file.text(), genes))
  }

  async function analyse(values: Record<string, number>) {
    setRunning(true)
    setError(null)
    // after 5 seconds, tell the user the server may still be starting up
    const timer = window.setTimeout(() => setSlow(true), 5000)
    try {
      const result = await predict(values)
      // No evidence is shown for an uncertain result (no subtype is reported), and if the
      // evidence call fails the result is still useful on its own.
      let evidence: ExplainResponse | null = null
      if (!result.uncertain) {
        try {
          evidence = await explain(values)
        } catch {
          // leave the evidence out
        }
      }
      onResult(result, evidence)
    } catch (e) {
      setError(describeError(e))
    } finally {
      window.clearTimeout(timer)
      setSlow(false)
      setRunning(false)
    }
  }

  async function run() {
    if (!parsed || !parsed.ok) return
    await analyse(parsed.values)
  }

  async function loadDemo(key: string) {
    setError(null)
    let result: ParseResult
    try {
      result = parseSample(await getDemo(key), genes)
    } catch (e) {
      // no file is loaded yet, so "Try again" would have nothing to re-run: the user clicks the demo again
      setError({ ...describeError(e), retry: false })
      return
    }
    setFileName(`demo-${key}.csv`)
    setParsed(result)
    if (result.ok && result.missing.length === 0) await analyse(result.values)
  }

  // run the demo from ?demo=... once; the ref stops a second run in React strict mode
  const autoRan = useRef(false)
  useEffect(() => {
    if (!autoDemo || autoRan.current) return
    autoRan.current = true
    void Promise.resolve().then(() => loadDemo(autoDemo))
    // eslint-disable-next-line react-hooks/exhaustive-deps -- run once on arrival
  }, [autoDemo])

  const canRun = parsed !== null && parsed.ok && parsed.missing.length === 0

  return (
    <section className="no-print">
      <h2>Add your data</h2>
      <p>
        Upload a .csv file with <strong>one sample</strong> on the log2(FPKM+0.1) scale. Either one
        header row of gene names and one row of values, or two columns named gene and value.
      </p>
      <label htmlFor="sample-file" className="field-label">
        Sample file (.csv)
      </label>
      <input id="sample-file" type="file" accept=".csv,.tsv,.txt" onChange={onFile} />

      <p className="demo-row">
        No file at hand? Try a demo:{' '}
        {DEMOS.map((d) => (
          <button key={d.key} onClick={() => loadDemo(d.key)} disabled={running}>
            Try demo: {d.label}
          </button>
        ))}
      </p>
      <p className="note">
        The demos are public GSE96058 (SCAN-B) samples, picked because the model is confident
        about them. They are not typical samples and only illustrate how the app works.
      </p>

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

      {running && slow && (
        <p role="status">The server may be waking up. This can take up to a minute.</p>
      )}

      {error && <ErrorNotice message={error.message} onRetry={error.retry ? run : undefined} />}
    </section>
  )
}

export default Upload