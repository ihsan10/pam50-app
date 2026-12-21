import { renderToStaticMarkup } from 'react-dom/server'
import { MemoryRouter } from 'react-router'
import { describe, expect, it } from 'vitest'
import AppRoutes from './AppRoutes'

const page = (path: string) =>
  renderToStaticMarkup(
    <MemoryRouter initialEntries={[path]}>
      <AppRoutes />
    </MemoryRouter>,
  )

describe('routes', () => {
  it('renders Home at /', () => {
    expect(page('/')).toContain('What this tool does')
  })

  it('renders Analysis at /analysis', () => {
    // the Upload form only appears once the model has loaded, so check what is always there
    const out = page('/analysis')
    expect(out).toContain('Loading model information')
    expect(out).not.toContain('What this tool does')
  })

  it('renders the Method page at /method (the model card needs the loaded model)', () => {
    const out = page('/method')
    expect(out).toContain('<h2>Method</h2>')
    expect(out).toContain('Model information is not available yet.')
  })

  it('has a navigation with three links and marks the current page', () => {
    const out = page('/method')
    const nav = out.slice(out.indexOf('<nav'), out.indexOf('</nav>'))
    expect(nav.match(/<a /g)).toHaveLength(3)
    expect(nav).toContain('href="/analysis"')
    expect(nav).toMatch(/aria-current="page"[^>]*>Method</)
  })

  it('Home states research use only and has both actions', () => {
    const out = page('/')
    expect(out).toContain('Research use only')
    expect(out).toMatch(/href="\/analysis"[^>]*>Run analysis</)
    expect(out).toMatch(/href="\/analysis\?demo=luma"[^>]*>Try demo data</)
  })

  it('has a skip link that points at the focusable content area', () => {
    const out = page('/')
    expect(out).toContain('href="#content"')
    expect(out).toMatch(/<main id="content" tabindex="-1"/)
  })
})
