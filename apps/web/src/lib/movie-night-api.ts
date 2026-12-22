import { cinemaTripSchema, watchLogEntrySchema, type CinemaTrip, type WatchLogEntry } from '@mcu/shared'
import {
  movieNightCandidateListSchema,
  movieNightSessionListSchema,
  movieNightSessionSchema,
  movieNightVoteResultSchema,
  type MovieNightCandidateList,
  type MovieNightSession,
  type MovieNightSessionList,
  type MovieNightVoteResult,
} from '@mcu/shared/movie-night'

import { parseOrThrowApiError, parseResponse } from '@/lib/api'
import { authFetch } from '@/lib/auth-tokens'

/**
 * Movie nights' calls — Batch 35 (§8.3, §8.4).
 *
 * **A module of its own since AL3** (#422), as `@mcu/shared/movie-night` is: `lib/api.ts` is in
 * the entry chunk, which had 410 bytes of its budget left (#393), and only the movie night pages
 * and a film's page need these. The contract test reads this file as it reads `lib/api.ts`.
 */

export async function fetchMovieNights(): Promise<MovieNightSessionList> {
  return parseResponse(await authFetch('/movie-night'), movieNightSessionListSchema)
}

/** The filters a night starts with — AE10 (#355), in place of the year box. */
export interface MovieNightFilters {
  underTwoHours?: boolean
  inNeitherDiary?: boolean
  fourK?: boolean
  /** A TMDB genre name. */
  genre?: string
}

/** A film as a night takes it. **Exactly one of `movieId` and `tmdbId`.** A film on the shelf reads
 *  its own metadata; one outside the Archive needs a title, because there is no row to read it
 *  from (Batch S7, `DECISIONS.md` #157). */
export interface FilmForNight {
  movieId?: string
  tmdbId?: number
  title?: string
  year?: number | null
  posterPath?: string | null
}

/** Start a night. AE10 (#355): `userIds` are who is watching, sent it as it starts. AL5 (#422):
 *  `film` is its first idea, and your pick, on a night started from a film's own page. */
export async function createMovieNight(
  filters: MovieNightFilters = {},
  plannedStart?: string,
  userIds: string[] = [],
  film?: FilmForNight,
): Promise<MovieNightSession> {
  return parseOrThrowApiError(
    await authFetch('/movie-night', { method: 'POST', body: JSON.stringify({ filters, plannedStart, userIds, film }) }),
    movieNightSessionSchema,
  )
}

/** AL5 (#422): "Did you watch it?", answered for everyone who was in and has not said, or for
 *  yourself alone; with null, taken back. */
export async function sayWatched(id: string, watched: boolean | null, everyone = true, suggestionId: string | null = null): Promise<MovieNightSession> {
  return parseOrThrowApiError(
    await authFetch(`/movie-night/${id}/log`, { method: 'POST', body: JSON.stringify({ watched, everyone, suggestionId }) }),
    movieNightSessionSchema,
  )
}

/** AN2 (#430): "Did you watch it?" after a cinema trip, answered as a night's is: here, beside it,
 *  for the one component that asks both. Null takes back the caller's answer. */
export async function sayTripWatched(id: string, watched: boolean | null, everyone = true): Promise<CinemaTrip> {
  return parseOrThrowApiError(
    await authFetch(`/cinema-trips/${id}/watched`, { method: 'POST', body: JSON.stringify({ watched, everyone }) }),
    cinemaTripSchema,
  )
}

/** AL5: stars for a viewing already in your diary; null takes them off. */
export async function rateViewing(viewingId: string, personalRating: number | null): Promise<WatchLogEntry> {
  return parseOrThrowApiError(
    await authFetch(`/watch-log/${viewingId}`, { method: 'PATCH', body: JSON.stringify({ personalRating }) }),
    watchLogEntrySchema,
  )
}

export async function joinMovieNight(inviteToken: string): Promise<MovieNightSession> {
  return parseOrThrowApiError(
    await authFetch(`/movie-night/join/${encodeURIComponent(inviteToken)}`, { method: 'POST' }),
    movieNightSessionSchema,
  )
}

export async function fetchMovieNight(id: string): Promise<MovieNightSession> {
  return parseResponse(await authFetch(`/movie-night/${id}`), movieNightSessionSchema)
}

/** Batch T4 — send tonight to the people ticked, as a push that opens it. AJ2 (#411): only
 *  them, at least one; there is no "everyone". One push per person per night. */
export async function sendMovieNight(id: string, userIds: string[]): Promise<MovieNightSession> {
  return parseOrThrowApiError(
    await authFetch(`/movie-night/${id}/send`, {
      method: 'POST',
      body: JSON.stringify({ userIds }),
    }),
    movieNightSessionSchema,
  )
}

/** End it for everyone. One still to come is called off, and the others are told (AL5, #422). */
export async function endMovieNight(id: string): Promise<MovieNightSession> {
  return parseOrThrowApiError(
    await authFetch(`/movie-night/${id}/end`, { method: 'POST' }),
    movieNightSessionSchema,
  )
}

/** AL5 (#422): a new time, or a first one. Only whoever started the night can; everyone else is
 *  told, and asked again whether they can make it. */
export async function moveMovieNight(id: string, plannedStart: string): Promise<MovieNightSession> {
  return parseOrThrowApiError(
    await authFetch(`/movie-night/${id}/move`, { method: 'POST', body: JSON.stringify({ plannedStart }) }),
    movieNightSessionSchema,
  )
}

/** AL4 (#422): "I'm done", or with `false` "Pick more". `waitingFor` is somebody who opened the
 *  night and went quiet, whom you have finished and no longer want to wait for. */
export async function finishPicking(id: string, done: boolean, waitingFor?: string): Promise<MovieNightSession> {
  return parseOrThrowApiError(
    await authFetch(`/movie-night/${id}/done`, { method: 'POST', body: JSON.stringify({ done, userId: waitingFor }) }),
    movieNightSessionSchema,
  )
}

/** AL4: "Can't make it", and taking it back. */
export async function sayCantMakeIt(id: string, cantMakeIt: boolean): Promise<MovieNightSession> {
  return parseOrThrowApiError(
    await authFetch(`/movie-night/${id}/cant-make-it`, { method: 'POST', body: JSON.stringify({ cantMakeIt }) }),
    movieNightSessionSchema,
  )
}

/** AL4: "Watch this tonight", which closes the picking; with null, "Choose another film". */
export async function settleMovieNight(id: string, suggestionId: string | null): Promise<MovieNightSession> {
  return parseOrThrowApiError(
    await authFetch(`/movie-night/${id}/settle`, { method: 'POST', body: JSON.stringify({ suggestionId }) }),
    movieNightSessionSchema,
  )
}

export async function fetchMovieNightCandidates(id: string): Promise<MovieNightCandidateList> {
  return parseResponse(
    await authFetch(`/movie-night/${id}/candidates`),
    movieNightCandidateListSchema,
  )
}

export async function castMovieNightVote(
  id: string,
  suggestionId: string,
  liked: boolean,
): Promise<MovieNightVoteResult> {
  return parseOrThrowApiError(
    await authFetch(`/movie-night/${id}/votes`, {
      method: 'POST',
      body: JSON.stringify({ suggestionId, liked }),
    }),
    movieNightVoteResultSchema,
  )
}

/** Put a film forward — Batch S7, `DECISIONS.md` #157. */
export async function suggestMovieNightFilm(
  id: string,
  input: FilmForNight,
): Promise<MovieNightCandidateList> {
  return parseOrThrowApiError(
    await authFetch(`/movie-night/${id}/suggestions`, {
      method: 'POST',
      body: JSON.stringify(input),
    }),
    movieNightCandidateListSchema,
  )
}

/** Something happened on the night. **None names a film or says who** (AE10, #355; a match too
 *  since AL4, #422): each phone reads the night again, as its reader may see it. `people`:
 *  somebody opened it, finished, or can or can't make it. `moved`, `logged`: a new time, and what
 *  was said of "Did you watch it?" (AL5). */
export interface MovieNightEvent {
  kind: 'vote' | 'match' | 'joined' | 'ended' | 'suggestion' | 'logged' | 'people' | 'settled' | 'moved'
  sessionId: string
}

/**
 * Watch a session's events — §8.4's realtime half, over `LISTEN`/`NOTIFY` and SSE.
 *
 * Same hand-rolled reader as the chat, for the same reason: `EventSource` cannot carry the
 * Authorization header. The heartbeat arrives as an SSE comment line (`: keep-alive`),
 * which has no `data:` prefix and is skipped here exactly as the spec intends.
 */
export async function* streamMovieNightEvents(
  id: string,
): AsyncGenerator<MovieNightEvent> {
  const response = await authFetch(`/movie-night/${id}/events`)
  if (!response.ok || !response.body) return
  const reader = response.body.getReader()
  const decoder = new TextDecoder()
  let buffer = ''

  while (true) {
    const { done, value } = await reader.read()
    if (done) break
    buffer += decoder.decode(value, { stream: true })
    let separator = buffer.indexOf('\n\n')
    while (separator !== -1) {
      const frame = buffer.slice(0, separator).trim()
      buffer = buffer.slice(separator + 2)
      if (frame.startsWith('data:')) {
        try {
          yield JSON.parse(frame.slice(5).trim()) as MovieNightEvent
        } catch {
          // One bad frame must not end the night.
        }
      }
      separator = buffer.indexOf('\n\n')
    }
  }
}
