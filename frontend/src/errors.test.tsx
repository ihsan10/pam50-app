import { renderToStaticMarkup } from 'react-dom/server'
import { describe, expect, it } from 'vitest'
import { ApiError } from './api'
import ErrorNotice from './ErrorNotice'
import { describeError } from './errors'

describe('describeError', () => {
  it('explains a network failure and allows a retry', () => {
    const v = describeError(new ApiError(0, 'Could not reach the server'))
    expect(v.message).toContain('Could not reach the server')
    expect(v.retry).toBe(true)
  })

  it('passes a 422 message through unchanged, without a retry', () => {
    const v = describeError(new ApiError(422, 'Missing genes: ESR1, MKI67'))
    expect(v.message).toBe('Missing genes: ESR1, MKI67')
    expect(v.retry).toBe(false)
  })

  it('hides raw server text on a 500', () => {
    const v = describeError(new ApiError(500, '{"detail":"Traceback (most recent call last)"}'))
    expect(v.message).not.toContain('{')
    expect(v.message).not.toContain('Traceback')
    expect(v.retry).toBe(true)
  })

  it('handles errors that are not ApiErrors', () => {
    const v = describeError(new Error('boom'))
    expect(v.message).not.toContain('boom')
    expect(v.retry).toBe(true)
  })
})

describe('ErrorNotice', () => {
  it('shows the 422 message and no retry button', () => {
    const { message } = describeError(
      new ApiError(422, 'Values below -3.3219 are impossible on log2(FPKM+0.1): ACTR3B.'),
    )
    const html = renderToStaticMarkup(<ErrorNotice message={message} />)
    expect(html).toContain('ACTR3B')
    expect(html).toContain('role="alert"')
    expect(html).not.toContain('Try again')
  })

  it('shows a Try again button for a network failure', () => {
    const { message } = describeError(new ApiError(0, 'x'))
    const html = renderToStaticMarkup(<ErrorNotice message={message} onRetry={() => {}} />)
    expect(html).toContain('Could not reach the server')
    expect(html).toContain('Try again')
  })
})