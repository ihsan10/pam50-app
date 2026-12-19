import { useOutletContext } from 'react-router'
import type { ModelInfo, PredictResponse } from './types'

export interface AppContext {
  model: ModelInfo | null
  result: PredictResponse | null
  setResult: (result: PredictResponse) => void
}

// Pages read the shared model and result through this hook.
export function useAppContext(): AppContext {
  return useOutletContext<AppContext>()
}
