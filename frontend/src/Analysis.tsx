import { useLocation } from 'react-router'
import { useAppContext } from './appContext'
import { readDemoParam } from './demoParam'
import Downloads from './Downloads'
import Evidence from './Evidence'
import LearnMoreSection from './LearnMoreSection'
import Reliability from './Reliability'
import ResultCard from './ResultCard'
import Upload from './Upload'

function Analysis() {
  const { model, result, evidence, setResult } = useAppContext()
  const { search } = useLocation()
  const demo = readDemoParam(search)

  return (
    <>
      {model && <Upload genes={model.genes} onResult={setResult} autoDemo={demo} />}
      {result && model && <ResultCard result={result} model={model} />}
      {result && evidence && !result.uncertain && <Evidence evidence={evidence} />}
      {result && model && <Reliability result={result} model={model} />}
      {result && <LearnMoreSection subtype={result.uncertain ? null : result.subtype} />}
      {result && model && <Downloads result={result} model={model} />}
    </>
  )
}

export default Analysis
