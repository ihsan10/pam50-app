import { useEffect, useState } from 'react'
import { getModel } from './api'
import type { ModelInfo } from './types'

function App() {
  const [model, setModel] = useState<ModelInfo | null>(null)
  const [failed, setFailed] = useState(false)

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
        <p>Upload and results will appear here (tickets #12 and #13).</p>
      </main>

      <footer role="status">{footer}</footer>
    </div>
  )
}

export default App