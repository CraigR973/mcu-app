import type { ReactNode } from 'react'
import { BrowserRouter } from 'react-router'

/**
 * The app's router (#403).
 *
 * React Router 7 makes each page change a React transition unless told otherwise: the page being
 * left stays on screen, with no sign that anything is loading, until the next page's code has
 * downloaded. On a phone with a weak signal a tap would seem to do nothing. The app shows its page
 * loader at once instead, as it did on React Router 6.
 */
export function AppRouter({ children }: { children: ReactNode }) {
  return <BrowserRouter useTransitions={false}>{children}</BrowserRouter>
}
