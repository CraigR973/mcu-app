import { z } from 'zod'

import { toldSchema } from './schemas'

/**
 * Movie nights — Batch 35 (§8.3, §8.4), in a module of their own since AL3 (#422).
 *
 * **Imported as `@mcu/shared/movie-night`, never through the package's index**, as
 * `@mcu/shared/people` is. The index is in the web's entry chunk, which had 410 bytes of its
 * budget left (#393): what only the movie night pages read is downloaded with them.
 */

/** One sitting.
 *
 *  `inviteToken` comes back only to people already in the session — it is the whole
 *  credential for joining, the same as Batch 27's gift slug. */
export const movieNightPersonSchema = z.object({
  id: z.string().uuid(),
  displayName: z.string().min(1),
})

/** Where a copy is, as a movie night shows it. */
export const movieNightPlaceSchema = z.object({
  location: z.string().nullable(), section: z.string().nullable(), shelf: z.string().nullable(),
})

export const movieNightMatchSchema = z.object({
  /** The night's own card for the film. Defaulted for an answer cached before AL4. */
  suggestionId: z.string().uuid().nullable().default(null),
  /** Null when the match is a film nobody owns, which Batch S7 made possible. */
  movieId: z.string().uuid().nullable(),
  title: z.string().min(1),
  /** Batch X12a: the film's year, so a match reads "The Exorcist (1973)". Defaulted for an
   *  API without it yet. */
  year: z.number().int().nullable().default(null),
  posterPath: z.string().nullable(),
  /** AE10 (#355), proposal D: how long it runs and where each copy is, so the match says which
   *  shelf; empty for a film nobody owns. Defaulted for an answer cached before AE10. */
  runtimeMinutes: z.number().int().nullable().default(null),
  places: z.array(movieNightPlaceSchema).default([]),
  /** When it was first logged as watched; null until it has been. */
  loggedAt: z.string().nullable().default(null),
})

/** AL4 (#422): the film "Watch this tonight" settled on, when, and whose tap it was. */
export const movieNightSettledSchema = z.object({
  film: movieNightMatchSchema,
  at: z.string(),
  by: movieNightPersonSchema.nullable().default(null),
})

/** Someone in the night. */
export const movieNightParticipantSchema = movieNightPersonSchema.extend({
  invited: z.boolean(),
  lastSeen: z.string().nullable().default(null),
  /** AL3 (#422): whether they have been told, until they have opened the night. Once a film is
   *  chosen, whether somebody coming has been told of that. */
  told: toldSchema.nullable().default(null),
  cantMakeIt: z.boolean().default(false),
})

export const movieNightSessionSchema = z.object({
  id: z.string().uuid(),
  status: z.enum(['open', 'ended']),
  filters: z.record(z.string(), z.unknown()),
  inviteToken: z.string().min(16),
  invitePath: z.string().min(1),
  participantCount: z.number().int().positive(),
  plannedStart: z.string().nullable().default(null),
  createdAt: z.string(),
  endedAt: z.string().nullable(),
  /** Batch T4 — who is in tonight, and whether each was sent it as a push. Defaulted, as
   *  #205 explains, so a night cached before these existed still parses offline. Since AE10,
   *  with how far each has got. */
  people: z.array(movieNightParticipantSchema).default([]),
  /** Who could still be sent it. Empty once the night ends. */
  invitable: z.array(movieNightPersonSchema).default([]),
  /** AL4 (#422): who started it. */
  startedById: z.string().uuid().nullable().default(null),
  /** The film at the head of the night: the one chosen, or null. */
  match: movieNightMatchSchema.nullable().default(null),
  settled: movieNightSettledSchema.nullable().default(null),
})

export const movieNightSessionListSchema = z.object({
  items: z.array(movieNightSessionSchema),
  total: z.number().int().nonnegative(),
  /** AE10 (#355), proposal A: who a new night can be sent to as it starts. */
  people: z.array(movieNightPersonSchema).default([]),
})

/** A film on a night's list or a watchlist (AT2, #474; AU2, #475). */
export const movieListFilmSchema = z.object({
  id: z.string().uuid(),
  /** Null for a film with no page here. */
  movieId: z.string().uuid().nullable(),
  tmdbId: z.number().int().nullable(),
  title: z.string().min(1),
  year: z.number().int().nullable(),
  posterPath: z.string().nullable(),
  runtimeMinutes: z.number().int().nullable(),
  places: z.array(movieNightPlaceSchema),
  owned: z.boolean(),
  /** Who has upvoted it, the reader first. */
  upvotes: z.array(movieNightPersonSchema),
  mine: z.boolean(),
  /** With a night named: how many upvotes are from people coming to it. */
  goingUpvotes: z.number().int().nonnegative().nullable(),
})

export const movieListSchema = z.object({
  items: z.array(movieListFilmSchema),
  total: z.number().int().nonnegative(),
  /** The film just added, and whether somebody had already upvoted it. */
  addedId: z.string().uuid().nullable(),
  alreadyThere: z.boolean(),
})

export const movieListIdeaSchema = z.object({
  movieId: z.string().uuid(),
  tmdbId: z.number().int().nullable(),
  title: z.string().min(1),
  year: z.number().int().nullable(),
  posterPath: z.string().nullable(),
  reason: z.enum(['worthARewatch', 'inNeitherDiary']),
})

export const movieListIdeasSchema = z.object({
  items: z.array(movieListIdeaSchema),
  total: z.number().int().nonnegative(),
})

/** A list two or more people share, with no date (AU2, #475). */
/** A film a copy of a past night can bring (#477). */
export const copyFilmListSchema = z.object({
  items: z.array(z.object({ id: z.string(), title: z.string(), year: z.number().nullable(), posterPath: z.string().nullable() })),
})
export type CopyFilmList = z.infer<typeof copyFilmListSchema>

export const watchlistSchema = z.object({
  id: z.string().uuid(),
  name: z.string().min(1),
  /** Everyone on it, the reader first. */
  people: z.array(movieNightPersonSchema),
  films: z.number().int().nonnegative(),
  /** The reader made it, so chooses who is on it, renames it and deletes it. */
  canManage: z.boolean(),
})

export const watchlistListSchema = z.object({
  items: z.array(watchlistSchema),
  total: z.number().int().nonnegative(),
  /** Everyone the reader could put on one. */
  people: z.array(movieNightPersonSchema),
})

export type Watchlist = z.infer<typeof watchlistSchema>
export type WatchlistList = z.infer<typeof watchlistListSchema>
export type MovieNightSession = z.infer<typeof movieNightSessionSchema>
export type MovieNightPerson = z.infer<typeof movieNightPersonSchema>
export type MovieNightSessionList = z.infer<typeof movieNightSessionListSchema>
export type MovieNightMatch = z.infer<typeof movieNightMatchSchema>
export type MovieNightParticipant = z.infer<typeof movieNightParticipantSchema>
export type MovieNightPlace = z.infer<typeof movieNightPlaceSchema>
export type MovieNightSettled = z.infer<typeof movieNightSettledSchema>
export type MovieList = z.infer<typeof movieListSchema>
export type MovieListFilm = z.infer<typeof movieListFilmSchema>
export type MovieListIdea = z.infer<typeof movieListIdeaSchema>
