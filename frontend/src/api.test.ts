import { afterEach, describe, expect, it, vi } from 'vitest'
import { explain, getDemo, getModel, predict } from './api'

afterEach(() => {
  vi.unstubAllEnvs()
  vi.unstubAllGlobals()
})

function mockFetch(body = '{}') {
  // a fresh Response per call: a response body can only be read once
  const f = vi.fn().mockImplementation(() => Promise.resolve(new Response(body, { status: 200 })))
  vi.stubGlobal('fetch', f)
  return f
}

describe('API address', () => {
  it('stays relative when VITE_API_URL is empty', async () => {
    vi.stubEnv('VITE_API_URL', '')
    const f = mockFetch()
    await getModel()
    expect(f.mock.calls[0][0]).toBe('/api/model')
  })

  it('prefixes VITE_API_URL and tolerates a trailing slash', async () => {
    vi.stubEnv('VITE_API_URL', 'https://api.example.com/')
    const f = mockFetch()
    await getModel()
    await predict({ ESR1: 1 })
    expect(f.mock.calls[0][0]).toBe('https://api.example.com/api/model')
    expect(f.mock.calls[1][0]).toBe('https://api.example.com/api/predict')
    expect(f.mock.calls[1][1]).toMatchObject({ method: 'POST' })
  })

  it('posts the explain call to /api/explain on the same address', async () => {
    vi.stubEnv('VITE_API_URL', 'https://api.example.com')
    const f = mockFetch()
    await explain({ ESR1: 1 })
    expect(f.mock.calls[0][0]).toBe('https://api.example.com/api/explain')
    expect(f.mock.calls[0][1]).toMatchObject({ method: 'POST', body: JSON.stringify({ values: { ESR1: 1 } }) })
  })

  it('does not prefix demo files, which are static files of the site itself', async () => {
    vi.stubEnv('VITE_API_URL', 'https://api.example.com')
    const f = mockFetch('ESR1\n1')
    await getDemo('basal')
    expect(f.mock.calls[0][0]).toBe('/demo/demo-basal.csv')
  })
})
