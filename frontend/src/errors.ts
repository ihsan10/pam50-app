import { ApiError } from './api'

export interface ErrorView {
  message: string
  retry: boolean
}

// Turns anything that can go wrong into one short, plain sentence for the user.
// Raw server text is only shown for 4xx errors, which our backend writes in plain words.
export function describeError(e: unknown): ErrorView {
  if (e instanceof ApiError) {
    if (e.status === 0) {
      return {
        message: 'Could not reach the server. Check that it is running and that you are online.',
        retry: true,
      }
    }
    if (e.status >= 500) {
      return {
        message: 'The server had a problem and could not finish the analysis. Please try again.',
        retry: true,
      }
    }
    return { message: e.message, retry: false }
  }
  return { message: 'Something unexpected went wrong. Please try again.', retry: true }
}