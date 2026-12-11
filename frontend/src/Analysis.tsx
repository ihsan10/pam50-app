import { useLocation } from 'react-router'
import { useAppContext } from './appContext'
import { readDemoParam } from './demoParam'
import ResultCard from './ResultCard'
import Upload from './Upload'

function Analysis() {
  const { model, result, setResult } = useAppContext()
  const { search } = useLocation()
  const demo = readDemoParam(search)

  return (
    <>
      {model && <Upload genes={model.genes} onResult={setResult} autoDemo={demo} />}
      {result && model && <ResultCard result={result} model={model} />}
    </>
  )
}

export default Analysis
