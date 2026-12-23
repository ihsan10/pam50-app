import type {
  BatchResponse,
  ExplainResponse,
  ModelInfo,
  PredictRequest,
  PredictResponse,
  ProjectResponse,
} from './types'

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

// In production the API lives at another address. VITE_API_URL is read when the app is
// built; when it is empty, calls stay relative ("/api/...") and go through the dev proxy.
function apiUrl(path: string): string {
  const base = (import.meta.env.VITE_API_URL as string | undefined) ?? ''
  return `${base.replace(/\/+$/, '')}${path}`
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
  return request<ModelInfo>(apiUrl('/api/model'))
}

export function predict(values: PredictRequest['values']): Promise<PredictResponse> {
  return request<PredictResponse>(apiUrl('/api/predict'), {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ values }),
  })
}

export function explain(values: PredictRequest['values']): Promise<ExplainResponse> {
  return request<ExplainResponse>(apiUrl('/api/explain'), {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ values }),
  })
}

export function project(values: PredictRequest['values']): Promise<ProjectResponse> {
  return request<ProjectResponse>(apiUrl('/api/project'), {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ values }),
  })
}

// Demo files are static CSVs served from public/demo. The dev server answers a missing
// file with the HTML page instead of a 404, so an answer that starts with "<" is a miss.
export async function getDemo(key: string): Promise<string> {
  let res: Response
  try {
    res = await fetch(`/demo/demo-${key}.csv`)
  } catch {
    throw new ApiError(0, 'Could not reach the server')
  }
  const text = res.ok ? await res.text() : ''
  if (!res.ok || text.trimStart().startsWith('<')) {
    throw new ApiError(404, 'The demo file could not be found.')
  }
  return text
}
export function predictBatch(
  samples: { name: string; values: Record<string, number> }[],
): Promise<BatchResponse> {
  return request<BatchResponse>(apiUrl('/api/batch'), {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ samples }),
  })
}
