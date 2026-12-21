import { useEffect, useState } from 'react'
import { Outlet } from 'react-router'
import { getModel } from './api'
import ErrorNotice from './ErrorNotice'
import Nav from './Nav'
import type { AppContext } from './appContext'
import type { ExplainResponse, ModelInfo, PredictResponse } from './types'

function App() {
  const [model, setModel] = useState<ModelInfo | null>(null)
  const [failed, setFailed] = useState(false)
  const [result, setResultState] = useState<PredictResponse | null>(null)
  const [evidence, setEvidence] = useState<ExplainResponse | null>(null)
  const [attempt, setAttempt] = useState(0)

  useEffect(() => {
    getModel()
      .then(setModel)
      .catch(() => setFailed(true))
  }, [attempt])

  function retry() {
    setFailed(false)
    setAttempt((n) => n + 1)
  }

  // the result and its evidence always change together, so a new result never shows old evidence
  function setResult(next: PredictResponse, nextEvidence: ExplainResponse | null) {
    setResultState(next)
    setEvidence(nextEvidence)
  }

  const context: AppContext = { model, result, evidence, setResult }

  let footer = 'Loading model information...'
  if (model) {
    footer = `Model v${model.version} (${model.model_type}) · expects ${model.input_scale}`
  } else if (failed) {
    footer = 'Backend not reachable. Start it with: uvicorn main:app --reload'
  }

  return (
    <div className="page">
      <header>
        <h1>PAM50 subtype classifier</h1>
        <p>Predict the PAM50 breast cancer subtype from the expression of 50 genes.</p>
      </header>

      <Nav />

      <main>
        <p className="disclaimer">
          Research use only. Agreement with the PAM50 algorithm, not a diagnosis.
        </p>
        {failed && (
          <ErrorNotice
            message="Could not reach the server. Check that it is running and that you are online."
            onRetry={retry}
          />
        )}
        <Outlet context={context} />
      </main>

      <footer role="status">{footer}</footer>
    </div>
  )
}

export default App