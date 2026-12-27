// @vitest-environment happy-dom
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { cleanup, render, screen } from '@testing-library/react'
import { afterEach, expect, it, vi } from 'vitest'

const api = vi.hoisted(() => ({ fetchAudit: vi.fn() }))
vi.mock('@/lib/api', async (importOriginal) => ({ ...(await importOriginal<typeof import('@/lib/api')>()), ...api }))

import ItemHistory from './ItemHistory'

afterEach(cleanup)

it('says which page went when a format changed, by its name — AS8 (CT60-03)', async () => {
  api.fetchAudit.mockResolvedValue({
    items: [
      {
        id: 'a1',
        actionType: 'update',
        actorName: 'Admin',
        createdAt: '2026-12-28T10:00:00Z',
        changes: {
          formats: { from: ['blu_ray'], to: ['4k_uhd'] },
          disc_page: { from: 'https://www.blu-ray.com/movies/Shutter-Island-Blu-ray/8130/', to: null },
        },
      },
      {
        id: 'a2',
        actionType: 'update',
        actorName: 'Admin',
        createdAt: '2026-12-27T10:00:00Z',
        changes: { disc_page: { from: 'No UK page.', to: null } },
      },
    ],
    total: 2,
  })
  render(
    <QueryClientProvider client={new QueryClient()}>
      <ItemHistory movieId="m1" />
    </QueryClientProvider>,
  )
  const lines = (await screen.findAllByRole('listitem')).map((line) => line.textContent)
  expect(lines).toContain('Disc details from: Shutter Island Blu-ray → —')
  expect(lines).toContain('Disc details from: No UK page. → —')
})
