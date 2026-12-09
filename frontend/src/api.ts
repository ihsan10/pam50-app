import type { ModelInfo, PredictRequest, PredictResponse } from './types'

export class ApiError extends Error {
  status: number

  constructor(status: number, message: string) {
    super(message)
    this.status = status
  }
}

// The backend reports errors in two shapes: our own {message, ...} and FastAPI's
// list of {loc, msg}. This turns either into one readable sentence.
function messageFrom(detail: unknown): string | undefined {
  if (typeof detail === 'string') return detail
  if (Array.isArray(detail)) {
    return (detail as { loc?: unknown[]; msg?: string }[])
      .map((d) => `${(d.loc ?? []).slice(2).join('.')}: ${d.msg ?? 'invalid value'}`)
      .join('; ')
  }
  if (detail && typeof detail === 'object' && 'message' in detail) {
    return String((detail as { message: unknown }).message)
  }
  return undefined
}

async function request<T>(url: string, init?: RequestInit): Promise<T> {
  let res: Response
  try {
    res = await fetch(url, init)
  } catch {
    throw new ApiError(0, 'Could not reach the server')
  }
  if (!res.ok) {
    let detail: unknown
    try {
      detail = (await res.json()).detail
    } catch {
      // the response had no JSON body: fall through to the generic message
    }
    throw new ApiError(res.status, messageFrom(detail) ?? `Server error (${res.status})`)
  }
  return (await res.json()) as T
}

export function getModel(): Promise<ModelInfo> {
  return request<ModelInfo>('/api/model')
}

export function predict(values: PredictRequest['values']): Promise<PredictResponse> {
  return request<PredictResponse>('/api/predict', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ values }),
  })
}