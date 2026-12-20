import { useOutletContext } from 'react-router'
import type { ExplainResponse, ModelInfo, PredictResponse } from './types'

export interface AppContext {
  model: ModelInfo | null
  result: PredictResponse | null
  evidence: ExplainResponse | null
  setResult: (result: PredictResponse, evidence: ExplainResponse | null) => void
}

// Pages read the shared model and result through this hook.
export function useAppContext(): AppContext {
  return useOutletContext<AppContext>()
}
