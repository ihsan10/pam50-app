import { useEffect, useState } from 'react'
import { getModel } from './api'
import Upload from './Upload'
import type { ModelInfo, PredictResponse } from './types'

function App() {
  const [model, setModel] = useState<ModelInfo | null>(null)
  const [failed, setFailed] = useState(false)
  const [result, setResult] = useState<PredictResponse | null>(null)

  useEffect(() => {
    getModel()
      .then(setModel)
      .catch(() => setFailed(true))
  }, [])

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

      <p className="disclaimer">
        Research use only. Agreement with the PAM50 algorithm, not a diagnosis.
      </p>

      <main>
        {model && <Upload genes={model.genes} onResult={setResult} />}
        {/* temporary: ticket #13 replaces this with a proper result card */}
        {result && <pre>{JSON.stringify(result, null, 2)}</pre>}
      </main>

      <footer role="status">{footer}</footer>
    </div>
  )
}

export default App