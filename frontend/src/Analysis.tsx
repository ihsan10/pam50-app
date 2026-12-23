import { useState } from 'react'
import { useLocation } from 'react-router'
import { explain, project } from './api'
import type { BatchEntry } from './batch'
import BatchTable from './BatchTable'
import { useAppContext } from './appContext'
import { readDemoParam } from './demoParam'
import Downloads from './Downloads'
import Evidence from './Evidence'
import LearnMoreSection from './LearnMoreSection'
import Reliability from './Reliability'
import ResultCard from './ResultCard'
import SampleMap from './SampleMap'
import Upload from './Upload'

function Analysis() {
  const { model, result, evidence, map, setResult } = useAppContext()
  const { search } = useLocation()
  const demo = readDemoParam(search)
  const [batch, setBatch] = useState<BatchEntry[] | null>(null)
  const [selected, setSelected] = useState<number | null>(null)

  function changeBatch(entries: BatchEntry[] | null) {
    setBatch(entries)
    setSelected(null)
  }

  // a row opens that sample's full result, with its evidence (none for an uncertain result) and map
  async function select(index: number) {
    const entry = batch?.[index]
    if (!entry?.result || !entry.values) return
    setSelected(index)
    let evidence = null
    if (!entry.result.uncertain) {
      try {
        evidence = await explain(entry.values)
      } catch {
        // the result is still useful without its evidence
      }
    }
    const map = await project(entry.values).catch(() => null)
    setResult(entry.result, evidence, map)
  }

  return (
    <>
      {model && <Upload genes={model.genes} onResult={setResult} autoDemo={demo} onBatch={changeBatch} />}
      {batch && model && <BatchTable entries={batch} model={model} selected={selected} onSelect={select} />}
      {result && model && <ResultCard result={result} model={model} />}
      {result && evidence && !result.uncertain && <Evidence evidence={evidence} />}
      {result && map && <SampleMap map={map} />}
      {result && model && <Reliability result={result} model={model} />}
      {result && <LearnMoreSection subtype={result.uncertain ? null : result.subtype} />}
      {result && model && <Downloads result={result} model={model} />}
    </>
  )
}

export default Analysis
