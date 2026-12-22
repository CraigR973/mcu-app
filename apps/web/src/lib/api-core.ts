import {
  apiErrorSchema,
  beyondSearchResponseSchema,
  collectionCopiesSchema,
  collectionItemSchema,
  duplicateCheckSchema,
  navSectionsSchema,
  pushDeviceStatusSchema,
  pushSubscriptionListSchema,
  pushSubscriptionSchema,
  searchResponseSchema,
  smartCollectionListSchema,
  vapidKeySchema,
  type BeyondSearchResponse,
  type CollectionCopy,
  type CollectionItem,
  type DuplicateCheck,
  type NavSections,
  type PushDeviceStatus,
  type PushSubscriptionList,
  type PushSubscriptionRecord,
  type SearchResponse,
  type SmartCollectionList,
  type VapidKey,
} from '@mcu/shared/core'
import type { Condition, DuplicateReason } from '@mcu/shared'
import { z, type ZodType } from 'zod'

import { authFetch } from './auth-tokens'

/**
 * The calls the app shell makes before any page has loaded — 22 Dec (#436).
 *
 * **Imported by the shell, never `lib/api.ts`.** Whatever the shell imports is in the entry
 * chunk, the one script a first open must download, which has a budget (#393). Sign-in's
 * neighbours live here: the request and error helpers every API module uses, the sidebar's
 * counts and pinned collections, search, the offline queue's disc writes, the push check and
 * a profile's photo. Pages import all of these through `lib/api.ts`, which re-exports this
 * module, so a page never needs to know which file a call lives in. A call moves here only
 * when something in the shell needs it; `entry-imports.test.ts` fails if the shell reaches
 * `lib/api.ts` or the shared index's schemas.
 */

/**
 * The server answered, and the answer was no.
 *
 * Distinguished from {@link NetworkError} because the two demand opposite handling: a
 * refusal is a fact the person can act on, while silence is a question that has to be
 * resolved before anything is reported.
 */
export class ApiError extends Error {
  constructor(
    message: string,
    readonly status: number,
    readonly detail?: unknown,
  ) {
    super(message)
    this.name = 'ApiError'
  }
}

/**
 * The request did not produce an answer.
 *
 * `mayHaveLanded` is the field the whole offline queue turns on. Only a request the
 * browser refused to make while reporting itself offline *definitely* never reached the
 * server; anything else — a connection that dropped a millisecond after the bytes went
 * out — might have been applied. Guessing "it never landed" and re-sending creates
 * duplicate discs and silently reverts newer edits, so the unknown case is never
 * retried on its own (`DECISIONS.md` #43).
 */
export class NetworkError extends Error {
  /** Set when a server answered with a 5xx or 408: it answered, so this is not "no signal". */
  readonly status?: number

  constructor(
    message: string,
    readonly mayHaveLanded: boolean,
    options?: { cause?: unknown; status?: number },
  ) {
    super(message, options)
    this.name = 'NetworkError'
    this.status = options?.status
  }
}

/**
 * `authFetch`, with a transport failure turned into a {@link NetworkError}.
 *
 * `fetch` rejects with a bare `TypeError` for everything from "you are on a train" to
 * "DNS is broken", and a `TypeError` reaching a mutation's `onError` is indistinguishable
 * from a bug in our own code. Classifying it here is what lets every write path decide
 * correctly without repeating the reasoning.
 */
export async function send(path: string, options: RequestInit = {}): Promise<Response> {
  let response: Response
  try {
    response = await authFetch(path, options)
  } catch (cause) {
    // `navigator.onLine === false` is the one case the browser is authoritative about:
    // it did not attempt the request, so the server cannot hold it.
    const offline = typeof navigator !== 'undefined' && !navigator.onLine
    throw new NetworkError(
      offline ? 'You are offline.' : 'Could not reach the server.',
      !offline,
      { cause },
    )
  }

  // A 5xx or a 408 is **not** the application answering. A gateway, a proxy, a captive
  // portal and a container that is still booting all produce one, and none of them can
  // say whether the write was applied — which is the definition of the unknown case.
  //
  // Found by driving the app with its API switched off: `fetch` *resolves* for a 503, so
  // a write that never reached the application was being classified as a refusal and
  // thrown away. An edit made on a train behind a captive portal would have vanished
  // silently (`DECISIONS.md` #45).
  if (response.status >= 500 || response.status === 408) {
    throw new NetworkError('The server did not answer.', true, { status: response.status })
  }
  return response
}

export async function errorMessage(response: Response): Promise<string> {
  try {
    const body: unknown = await response.json()
    const parsed = apiErrorSchema.parse(body)
    return parsed.error ?? parsed.detail ?? `HTTP ${response.status}`
  } catch {
    // A proxy or network edge can return HTML. The status is still useful to the caller.
  }
  return `HTTP ${response.status}`
}

/**
 * `unknown` as the schema's *input* type, because that is what arrives: the body is
 * parsed, not trusted. Typing it `ZodType<T>` quietly required input and output to match,
 * which ruled out `.default()` — and Batch T2 needs one, so a response the service worker
 * cached before a field existed still parses offline.
 */
export type ResponseSchema<T> = ZodType<T, unknown>

/** Exported, as {@link parseOrThrowApiError} is, for `lib/movie-night-api.ts` (AL3). */
export async function parseResponse<T>(response: Response, schema: ResponseSchema<T>): Promise<T> {
  if (!response.ok) throw new ApiError(await errorMessage(response), response.status)
  const body: unknown = await response.json()
  return schema.parse(body)
}

/** As `parseResponse`, but a refused request raises a typed {@link ApiError}. Exported for
 *  `lib/people-api.ts` (AJ3), which keeps its calls out of the entry chunk. */
export async function parseOrThrowApiError<T>(
  response: Response,
  schema: ResponseSchema<T>,
): Promise<T> {
  if (!response.ok) {
    let detail: unknown
    try {
      detail = ((await response.clone().json()) as { detail?: unknown }).detail
    } catch {
      /* not JSON — the status is still the answer */
    }
    throw new ApiError(await errorMessage(response), response.status, detail)
  }
  const body: unknown = await response.json()
  return schema.parse(body)
}

export async function fetchCopies(
  movieId: string,
  /** Include discs that have been sold or donated. Off by default, because everywhere
   *  else "copies" means the ones you still own — §4.4. The film's page turns it on so
   *  "removes from active views" does not come to mean "unreachable". */
  includeSold = false,
): Promise<CollectionCopy[]> {
  const path = includeSold ? `/movies/${movieId}/copies?includeSold=true` : `/movies/${movieId}/copies`
  return parseResponse(await authFetch(path), collectionCopiesSchema)
}

export async function fetchSearch(q: string, limit = 20): Promise<SearchResponse> {
  const params = new URLSearchParams({ q, limit: String(limit) })
  return parseResponse(await authFetch(`/search?${params}`), searchResponseSchema)
}

/** Batch T2 — films matching a search that are *not* on the shelf, from TMDB. */
export async function fetchSearchBeyond(q: string): Promise<BeyondSearchResponse> {
  const params = new URLSearchParams({ q })
  return parseResponse(await authFetch(`/search/beyond?${params}`), beyondSearchResponseSchema)
}

export function posterUrl(path: string | null, size = 'w342'): string {
  if (!path) return '/placeholder-poster.svg'
  return `https://image.tmdb.org/t/p/${size}${path}`
}

export const FORMATS = [
  { value: '4k_uhd', label: '4K UHD' },
  { value: 'blu_ray', label: 'Blu-ray' },
  { value: 'dvd', label: 'DVD' },
  { value: 'download', label: 'Digital' },
] as const

export function formatLabel(value: string | null): string | null {
  if (!value) return null
  return FORMATS.find((format) => format.value === value)?.label ?? value.replaceAll('_', ' ')
}

/** The editable field set, exactly as `PUT`/`POST` accept it. Kept as one interface so
 *  the add form and the edit form cannot drift into sending different shapes. */
export interface CollectionItemFields {
  formats: string[]
  location?: string | null
  section?: string | null
  shelf?: string | null
  subCategory?: string | null
  /** Batch U2. Left out, the API keeps what is there, so an older build cannot clear it. */
  edition?: string | null
  notes?: string | null
  condition?: Condition | null
  hasPlaybackIssues: boolean
  playbackNotes?: string | null
  purchasePrice?: string | null
  purchaseSource?: string | null
  purchaseDate?: string | null
}

/** Thrown when the API refuses an unconfirmed duplicate, carrying what the §3.5 prompt
 *  needs. A plain `Error` would reduce the 409 body to a string and lose the copies. */
export class DuplicateItemError extends Error {
  constructor(readonly duplicate: DuplicateCheck) {
    super('This film is already in the collection')
    this.name = 'DuplicateItemError'
  }
}

/** Which film a disc is added to: one the catalogue has, a TMDB film, a TMDB series (Batch
 *  Y5), or a title TMDB does not have (Batch Y5), filed as not a film. */
export type FilmReference = { movieId: string } | { tmdbId: number } | { tmdbTvId: number } | { title: string }

/**
 * What the add form knows beside the film's reference — Batch X10 (#280): the scanned
 * barcode, so a box already on a shelf is named, and the film's title and year as shown, so
 * an unidentified owned film of that title is too.
 */
export interface DuplicateHints {
  barcode?: string | null
  title?: string | null
  year?: number | null
}

export async function checkDuplicate(
  film: FilmReference,
  formats: string[],
  hints: DuplicateHints = {},
): Promise<DuplicateCheck> {
  const params = new URLSearchParams()
  if ('movieId' in film) params.set('movieId', film.movieId)
  else if ('tmdbId' in film) params.set('tmdbId', String(film.tmdbId))
  else if ('tmdbTvId' in film) params.set('tmdbTvId', String(film.tmdbTvId))
  else params.set('title', film.title)
  for (const format of formats) params.append('format', format)
  if (hints.barcode) params.set('barcode', hints.barcode)
  if (hints.title) params.set('filmTitle', hints.title)
  if (hints.year) params.set('filmYear', String(hints.year))
  return parseResponse(await authFetch(`/collection/duplicate-check?${params}`), duplicateCheckSchema)
}

export type AddCollectionItemInput = CollectionItemFields & {
  clientRequestId?: string
  movieId?: string
  tmdbId?: number
  /** Batch Y5: a TMDB series, by its own id. */
  tmdbTvId?: number
  /** Batch Y5: a disc TMDB does not have, by its title alone. */
  title?: string
  barcode?: string
  confirmDuplicate?: DuplicateReason
}

export async function addCollectionItem(
  input: AddCollectionItemInput,
): Promise<CollectionItem> {
  const response = await send('/collection', { method: 'POST', body: JSON.stringify(input) })
  if (response.status === 409) {
    const body: unknown = await response.json()
    const parsed = z.object({ detail: duplicateCheckSchema }).safeParse(body)
    if (parsed.success) throw new DuplicateItemError(parsed.data.detail)
    const reused = z.object({ detail: z.object({ code: z.literal('CLIENT_REQUEST_ID_REUSED'), message: z.string() }) }).safeParse(body)
    if (reused.success) throw new ApiError(reused.data.detail.message, 409)
    throw new Error('This film is already in the collection')
  }
  return parseOrThrowApiError(response, collectionItemSchema)
}

/** Thrown when a queued edit is refused because the disc changed after it was made. */
export class StaleEditError extends Error {
  constructor(readonly current: CollectionItem) {
    super('This disc changed after your edit was made.')
    this.name = 'StaleEditError'
  }
}

export type UpdateCollectionItemInput = CollectionItemFields & {
  /**
   * The `updatedAt` this edit was made against.
   *
   * Sent by anything that may have been composed a while ago — which offline is
   * everything. Without it the server has no way to refuse a stale write, and a queued
   * edit flushed after someone else moved the disc would silently win.
   */
  baseUpdatedAt?: string
}

export async function updateCollectionItem(
  itemId: string,
  input: UpdateCollectionItemInput,
): Promise<CollectionItem> {
  const response = await send(`/collection/${itemId}`, {
    method: 'PUT',
    body: JSON.stringify(input),
  })
  if (response.status === 409) {
    const body: unknown = await response.json()
    const parsed = z
      .object({ detail: z.object({ code: z.literal('STALE_EDIT'), current: collectionItemSchema }) })
      .safeParse(body)
    if (parsed.success) throw new StaleEditError(parsed.data.detail.current)
  }
  return parseOrThrowApiError(response, collectionItemSchema)
}

export async function deleteCollectionItem(itemId: string): Promise<CollectionItem> {
  return parseOrThrowApiError(
    await send(`/collection/${itemId}`, { method: 'DELETE' }),
    collectionItemSchema,
  )
}

export async function fetchSmartCollections(pinned?: boolean): Promise<SmartCollectionList> {
  const suffix = pinned === undefined ? '' : `?pinned=${String(pinned)}`
  return parseResponse(await authFetch(`/smart-collections${suffix}`), smartCollectionListSchema)
}

/** Which self-hiding destinations have anything behind them.
 *
 *  Read by the shell on every page, so it is deliberately the cheapest call in the app:
 *  four `COUNT(*)`s in one round trip, where the alternative was fetching four full lists
 *  to discover they were empty. */
export async function fetchNavSections(): Promise<NavSections> {
  return parseResponse(await authFetch('/nav/sections'), navSectionsSchema)
}

export async function fetchVapidKey(): Promise<VapidKey> {
  return parseResponse(await authFetch('/notifications/vapid-key'), vapidKeySchema)
}

export async function fetchPushSubscriptions(): Promise<PushSubscriptionList> {
  return parseResponse(await authFetch('/notifications/subscriptions'), pushSubscriptionListSchema)
}

/** Batch X3: what the server holds for this browser's subscription, by its endpoint. */
export async function fetchPushDeviceStatus(endpoint: string): Promise<PushDeviceStatus> {
  return parseResponse(
    await authFetch('/notifications/subscriptions/status', {
      method: 'POST',
      body: JSON.stringify({ endpoint }),
    }),
    pushDeviceStatusSchema,
  )
}

/**
 * Register this browser.
 *
 * The body is the browser's own `subscription.toJSON()` plus a label, passed through
 * without transcription — `p256dh` retyped by hand is a subscription that encrypts to
 * nobody, and the push service still answers `201`.
 */
export async function registerPushSubscription(
  subscription: PushSubscriptionJSON,
  deviceLabel: string,
): Promise<PushSubscriptionRecord> {
  const query = new URLSearchParams({ userAgent: navigator.userAgent.slice(0, 300) })
  return parseOrThrowApiError(
    await authFetch(`/notifications/subscriptions?${query.toString()}`, {
      method: 'POST',
      body: JSON.stringify({ ...subscription, deviceLabel }),
    }),
    pushSubscriptionSchema,
  )
}

/** AA7: binary reads stay private; empty photos are a normal initial fallback. */
export async function fetchProfilePhoto(profileId: string): Promise<Blob | null> {
  const response = await authFetch(`/profile-photos/${encodeURIComponent(profileId)}`)
  if (response.status === 404) return null
  if (!response.ok) throw new ApiError(await errorMessage(response), response.status)
  return response.blob()
}
