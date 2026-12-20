// @vitest-environment happy-dom
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { cleanup, render, waitFor } from '@testing-library/react'
import { renderToStaticMarkup } from 'react-dom/server'
import { MemoryRouter } from 'react-router'
import { afterEach, describe, expect, it, vi } from 'vitest'

import type { PushHealth } from '@/lib/push-health'

import { PushHealthBanner, PushStoppedNotice } from './PushHealthBanner'

const heal = vi.hoisted(() => vi.fn<() => Promise<PushHealth>>())
vi.mock('@/lib/push-health', () => ({ healPush: heal }))
vi.mock('@/lib/api', () => ({ fetchPushSubscriptions: () => Promise.resolve({ items: [], total: 1, stoppedAt: null }) }))

function markup(devices: { items: never[]; total: number; stoppedAt: string | null }) {
  return renderToStaticMarkup(
    <MemoryRouter>
      <PushStoppedNotice devices={devices} />
    </MemoryRouter>,
  )
}

describe('PushStoppedNotice — Batch X3', () => {
  it('stays until notifications are on again, when the last device was refused', () => {
    const html = markup({ items: [], total: 0, stoppedAt: '2026-10-08T00:21:00Z' })
    expect(html).toContain('Notifications stopped reaching your phone on 8 Oct.')
    expect(html).toContain('href="/settings"')
  })

  it('is not there with a live device, or when nothing was ever refused', () => {
    expect(markup({ items: [], total: 0, stoppedAt: null })).toBe('')
    expect(markup({ items: [], total: 1, stoppedAt: null })).toBe('')
  })
})

describe('once this phone has been mended (#429)', () => {
  afterEach(cleanup)

  async function open(health: PushHealth, notifications: string | null) {
    heal.mockReset().mockResolvedValue(health)
    const client = new QueryClient({ defaultOptions: { queries: { retry: false } } })
    client.setQueryData(['own-attention', 'craig'], { notifications })
    render(
      <QueryClientProvider client={client}>
        <MemoryRouter><PushHealthBanner /></MemoryRouter>
      </QueryClientProvider>,
    )
    await waitFor(() => expect(heal).toHaveBeenCalled())
    await new Promise((resolve) => setTimeout(resolve))
    return client.getQueryState(['own-attention', 'craig'])?.isInvalidated
  }

  it('has Home ask again only if it had said the phone was getting none', async () => {
    expect(await open({ state: 'live' }, 'noDevice')).toBe(true)
    cleanup()
    expect(await open({ state: 'live' }, null)).toBe(false)
  })

  it('leaves what Home said when the phone could not be mended', async () => {
    expect(await open({ state: 'stopped', since: null }, 'noDevice')).toBe(false)
  })
})
