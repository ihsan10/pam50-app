import { useAppContext } from './appContext'
import ModelCard from './ModelCard'

function Method() {
  const { model } = useAppContext()

  return (
    <section>
      <h2>Method</h2>
      {model ? <ModelCard model={model} /> : <p>Model information is not available yet.</p>}
    </section>
  )
}

export default Method
