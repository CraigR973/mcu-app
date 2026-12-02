// @vitest-environment happy-dom
import { lazy, Suspense, type ComponentType, type ReactNode } from 'react'
import { act, cleanup, fireEvent, render, screen } from '@testing-library/react'
import { BrowserRouter, Link, Route, Routes } from 'react-router'
import { afterEach, beforeEach, describe, expect, it } from 'vitest'
import { AppRouter } from './AppRouter'

/** Two pages; the second one's code has not arrived until `arrive` is called. */
function twoPages(Router: ComponentType<{ children: ReactNode }>) {
  let arrive!: () => void
  const Later = lazy(
    () =>
      new Promise<{ default: ComponentType }>((resolve) => {
        arrive = () => resolve({ default: () => <h1>Later</h1> })
      }),
  )
  render(
    <Router>
      <Suspense fallback={<p>Loading the page</p>}>
        <Routes>
          <Route path="/" element={<Link to="/later">Go to the later page</Link>} />
          <Route path="/later" element={<Later />} />
        </Routes>
      </Suspense>
    </Router>,
  )
  return () => arrive()
}

describe('the app router (#403)', () => {
  beforeEach(() => window.history.replaceState(null, '', '/'))
  afterEach(() => {
    cleanup()
    window.history.replaceState(null, '', '/')
  })

  it('shows the page loader at once while the next page loads, as on React Router 6', async () => {
    const arrive = twoPages(AppRouter)
    fireEvent.click(screen.getByRole('link', { name: 'Go to the later page' }))

    expect(screen.getByText('Loading the page')).toBeTruthy()
    expect(screen.queryByRole('link', { name: 'Go to the later page' })).toBeNull()

    await act(async () => arrive())
    expect(await screen.findByRole('heading', { name: 'Later' })).toBeTruthy()
    expect(window.location.pathname).toBe('/later')
  })

  it('needs telling: left to its default, React Router 7 keeps the old page up with no sign of loading', async () => {
    const arrive = twoPages(BrowserRouter)
    fireEvent.click(screen.getByRole('link', { name: 'Go to the later page' }))

    expect(screen.queryByText('Loading the page')).toBeNull()
    expect(screen.getByRole('link', { name: 'Go to the later page' })).toBeTruthy()

    await act(async () => arrive())
    expect(await screen.findByRole('heading', { name: 'Later' })).toBeTruthy()
  })
})
