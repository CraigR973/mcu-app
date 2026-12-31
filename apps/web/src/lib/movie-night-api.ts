import {
  movieListIdeasSchema,
  movieListSchema,
  copyFilmListSchema,
  watchlistListSchema,
  watchlistSchema,
  type Watchlist,
  type WatchlistList,
  movieNightSessionListSchema,
  movieNightSessionSchema,
  type MovieList,
  type CopyFilmList,
  type MovieNightSession,
  type MovieNightSessionList,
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

/** A film as the list takes it. **Exactly one of `movieId` and `tmdbId`.** A film on the shelf reads
 *  its own metadata; one outside the Archive needs a title, because there is no row to read it
 *  from (Batch S7, `DECISIONS.md` #157). */
export interface FilmForNight {
  movieId?: string
  tmdbId?: number
  title?: string
  year?: number | null
  posterPath?: string | null
}

/** Start a night. `userIds` are who is watching, sent it as it starts. */
export async function createMovieNight(plannedStart?: string, userIds: string[] = []): Promise<MovieNightSession> {
  return parseOrThrowApiError(
    await authFetch('/movie-night', { method: 'POST', body: JSON.stringify({ plannedStart, userIds }) }),
    movieNightSessionSchema,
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

export async function sayCantMakeIt(id: string, cantMakeIt: boolean): Promise<MovieNightSession> {
  return parseOrThrowApiError(
    await authFetch(`/movie-night/${id}/cant-make-it`, { method: 'POST', body: JSON.stringify({ cantMakeIt }) }),
    movieNightSessionSchema,
  )
}

/** AL4: "Watch this tonight", which closes the picking; with null, "Choose another film". */
export async function settleMovieNight(id: string, filmId: string | null): Promise<MovieNightSession> {
  return parseOrThrowApiError(
    await authFetch(`/movie-night/${id}/settle`, { method: 'POST', body: JSON.stringify({ filmId }) }),
    movieNightSessionSchema,
  )
}

/** Which list: one night's, or one watchlist (AU2, #475). */
export type ListOn = { nightId: string } | { watchlistId: string }

const on = (list: ListOn) => new URLSearchParams(list).toString()

export async function fetchMovieList(list: ListOn): Promise<MovieList> {
  return parseResponse(await authFetch(`/movie-list?${on(list)}`), movieListSchema)
}

/** Add any film; one already on the list is upvoted. */
export async function addToMovieList(list: ListOn, film: FilmForNight): Promise<MovieList> {
  return parseOrThrowApiError(
    await authFetch('/movie-list', { method: 'POST', body: JSON.stringify({ ...list, ...film }) }),
    movieListSchema,
  )
}

export async function upvoteListFilm(id: string, upvoted: boolean): Promise<MovieList> {
  return parseOrThrowApiError(
    await authFetch(`/movie-list/${id}/upvote`, { method: 'PUT', body: JSON.stringify({ on: upvoted }) }),
    movieListSchema,
  )
}

/** Off a watchlist, whoever wants it; off a night, a copied film nobody has upvoted. */
export async function removeListFilm(id: string): Promise<MovieList> {
  return parseOrThrowApiError(await authFetch(`/movie-list/${id}`, { method: 'DELETE' }), movieListSchema)
}

export async function fetchMovieIdeas(list: ListOn) {
  return parseResponse(await authFetch(`/movie-list/ideas?${on(list)}`), movieListIdeasSchema)
}

/** The films a copy of a night can bring. */
export async function fetchCopyFilms(id: string): Promise<CopyFilmList> {
  return parseResponse(await authFetch(`/movie-night/${id}/copy`), copyFilmListSchema)
}

/** A new night with another's people and the films named, or all of them. */
export async function copyMovieNight(id: string, plannedStart?: string, films?: string[]): Promise<MovieNightSession> {
  return parseOrThrowApiError(
    await authFetch(`/movie-night/${id}/copy`, { method: 'POST', body: JSON.stringify({ plannedStart, films }) }),
    movieNightSessionSchema,
  )
}

export async function fetchWatchlists(): Promise<WatchlistList> {
  return parseResponse(await authFetch('/watchlists'), watchlistListSchema)
}

export async function fetchWatchlist(id: string): Promise<Watchlist> {
  return parseResponse(await authFetch(`/watchlists/${id}`), watchlistSchema)
}

export async function createWatchlist(name: string, userIds: string[]): Promise<Watchlist> {
  return parseOrThrowApiError(
    await authFetch('/watchlists', { method: 'POST', body: JSON.stringify({ name, userIds }) }),
    watchlistSchema,
  )
}

export async function updateWatchlist(id: string, change: { name?: string; userIds?: string[] }): Promise<Watchlist> {
  return parseOrThrowApiError(
    await authFetch(`/watchlists/${id}`, { method: 'PATCH', body: JSON.stringify(change) }),
    watchlistSchema,
  )
}

export async function deleteWatchlist(id: string): Promise<void> {
  const response = await authFetch(`/watchlists/${id}`, { method: 'DELETE' })
  if (!response.ok) throw new Error('The watchlist could not be deleted.')
}

/** Anybody can, whenever they like. Its maker is followed by whoever has been on it longest. */
export async function leaveWatchlist(id: string): Promise<void> {
  const response = await authFetch(`/watchlists/${id}/leave`, { method: 'POST' })
  if (!response.ok) throw new Error('You are still on the watchlist. Try again.')
}

/** Something happened on the night. None names a film or says who: each phone reads the night
 *  again. */
export interface MovieNightEvent {
  kind: 'joined' | 'ended' | 'people' | 'settled' | 'moved' | 'list'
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
