import type { Demo, Explanation, ModelInfo, Prediction, Projected, Reference, Sample, ValidationReport } from './types'

const BASE = (import.meta.env.VITE_API_URL as string | undefined) ?? ''

export class ApiError extends Error {
  constructor(message: string, public status?: number) { super(message) }
}

async function call<T>(path: string, init?: RequestInit, retries = 1): Promise<T> {
  let res: Response
  try {
    res = await fetch(BASE + path, { headers: { 'Content-Type': 'application/json' }, ...init })
  } catch {
    if (retries > 0) { await new Promise(r => setTimeout(r, 1500)); return call(path, init, retries - 1) }
    throw new ApiError('Could not reach the server. It may be waking up, so wait a minute and try again.')
  }
  if (!res.ok) {
    let detail = ''
    try { const j = await res.json(); detail = typeof j.detail === 'string' ? j.detail : JSON.stringify(j.detail) } catch { /* ignore */ }
    if (res.status === 422 && detail.includes('too_long')) throw new ApiError('Too many samples. The limit is 1,000 per run.', 422)
    throw new ApiError(detail || `Request failed (${res.status}).`, res.status)
  }
  return res.json() as Promise<T>
}

const post = <T,>(path: string, body: unknown) => call<T>(path, { method: 'POST', body: JSON.stringify(body) })

export const api = {
  model: () => call<ModelInfo>('/api/model'),
  reference: () => call<Reference>('/api/reference'),
  demos: () => call<Demo[]>('/api/demos'),
  validate: (input_scale: string, samples: Sample[]) => post<ValidationReport[]>('/api/validate', { input_scale, samples }),
  predict: (input_scale: string, samples: Sample[]) => post<Prediction[]>('/api/predict', { input_scale, samples }),
  explain: (input_scale: string, sample: Sample, target?: string) =>
    post<Explanation>('/api/explain', { input_scale, sample, target }),
  project: (input_scale: string, samples: Sample[]) => post<Projected[]>('/api/project', { input_scale, samples }),
}
