import { tokenPairSchema, type TokenPair } from '@mcu/shared'
import {
  erasedSchema,
  erasePlanSchema,
  peopleResponseSchema,
  personRowSchema,
  setupLinkCheckSchema,
  setupLinkIssuedSchema,
  type Erased,
  type ErasePlan,
  type PeopleResponse,
  type PersonRow,
  type SetupLinkIssued,
} from '@mcu/shared/people'

import { parseOrThrowApiError } from '@/lib/api'
import { API_BASE, authFetch } from '@/lib/auth-tokens'

/**
 * AJ3 (#411): the People screen's calls and the setup page's.
 *
 * **A module of its own**, as `@mcu/shared/people` is: `lib/api.ts` is in the entry chunk,
 * which has under 1 kB of its budget left (#393), and only these two pages need this. The
 * contract test reads this file as it reads `lib/api.ts`.
 */

/** A call that needs no session: the setup link in the body is the credential. Shaped as
 *  `authFetch` is, so the contract test reads its method. */
async function publicFetch(path: string, options: RequestInit): Promise<Response> {
  return fetch(`${API_BASE}${path}`, {
    ...options,
    headers: { 'Content-Type': 'application/json' },
  })
}

export async function fetchPeople(): Promise<PeopleResponse> {
  return parseOrThrowApiError(await authFetch('/admin/people'), peopleResponseSchema)
}

export async function addPerson(input: {
  displayName: string
  access: 'full' | 'member'
}): Promise<SetupLinkIssued> {
  return parseOrThrowApiError(
    await authFetch('/admin/people', { method: 'POST', body: JSON.stringify(input) }),
    setupLinkIssuedSchema,
  )
}

export async function changePerson(
  id: string,
  input: { access?: 'full' | 'member'; keepsShelves?: boolean },
): Promise<PersonRow> {
  return parseOrThrowApiError(
    await authFetch(`/admin/people/${id}`, { method: 'PATCH', body: JSON.stringify(input) }),
    personRowSchema,
  )
}

export async function pausePerson(id: string): Promise<PersonRow> {
  return parseOrThrowApiError(
    await authFetch(`/admin/people/${id}/pause`, { method: 'POST' }),
    personRowSchema,
  )
}

export async function resumePerson(id: string): Promise<PersonRow> {
  return parseOrThrowApiError(
    await authFetch(`/admin/people/${id}/resume`, { method: 'POST' }),
    personRowSchema,
  )
}

/** Clears the PIN, signs the person out everywhere, and issues a link (the only one live). */
export async function resetPerson(id: string): Promise<SetupLinkIssued> {
  return parseOrThrowApiError(
    await authFetch(`/admin/people/${id}/reset`, { method: 'POST' }),
    setupLinkIssuedSchema,
  )
}

export async function setAssistantLimits(
  id: string,
  input: { dailyMessageCap?: number; dailyCostCapUsd?: string },
): Promise<PersonRow> {
  return parseOrThrowApiError(
    await authFetch(`/admin/people/${id}/assistant-limits`, {
      method: 'PUT',
      body: JSON.stringify(input),
    }),
    personRowSchema,
  )
}

/** AS6 (PV59-03): the dry run for "Remove and erase". Reads only. */
export async function fetchErasePlan(id: string): Promise<ErasePlan> {
  return parseOrThrowApiError(await authFetch(`/admin/people/${id}/erase`), erasePlanSchema)
}

/** Erases a paused person at the dry run's exact counts: their name typed, and the dry run's
 *  fingerprint, so the API refuses if anything changed since it was shown. */
export async function erasePerson(
  id: string,
  input: { confirmName: string; fingerprint: string },
): Promise<Erased> {
  return parseOrThrowApiError(
    await authFetch(`/admin/people/${id}/erase`, { method: 'POST', body: JSON.stringify(input) }),
    erasedSchema,
  )
}

/** Whose account a link sets up. A link that does not work is one refusal, whatever the
 *  reason, raised as the API's own sentence. */
export async function checkSetupLink(token: string): Promise<{ displayName: string }> {
  return parseOrThrowApiError(
    await publicFetch('/auth/setup/check', { method: 'POST', body: JSON.stringify({ token }) }),
    setupLinkCheckSchema,
  )
}

/** Spends the link, sets the PIN and returns the new session's tokens. */
export async function completeSetup(token: string, pin: string): Promise<TokenPair> {
  return parseOrThrowApiError(
    await publicFetch('/auth/setup/complete', {
      method: 'POST',
      body: JSON.stringify({ token, pin }),
    }),
    tokenPairSchema,
  )
}

/** The link to send: the token in the fragment, which no server sees or logs. */
export function setupLinkFor(token: string, origin: string = window.location.origin): string {
  return `${origin}/setup#${token}`
}
