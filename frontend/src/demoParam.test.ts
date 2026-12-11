import { describe, expect, it } from 'vitest'
import { readDemoParam } from './demoParam'

describe('readDemoParam', () => {
  it('returns a known demo key', () => {
    expect(readDemoParam('?demo=luma')).toBe('luma')
    expect(readDemoParam('demo=her2&x=1')).toBe('her2')
  })

  it('returns null when missing or unknown', () => {
    expect(readDemoParam('')).toBeNull()
    expect(readDemoParam('?demo=')).toBeNull()
    expect(readDemoParam('?demo=nope')).toBeNull()
    expect(readDemoParam('?other=luma')).toBeNull()
  })
})
