import { z } from 'zod'

import { toldSchema, whyNotToldSchema } from './schemas'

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
  /** AL4 (#422): its card on the night's list, which is what is settled on. Defaulted for an
   *  answer from before AL4. */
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

/** AL4: a film that came closest, and who picked it. */
export const movieNightClosestSchema = z.object({
  film: movieNightMatchSchema,
  pickedBy: z.array(movieNightPersonSchema),
})

/** AL5 (#422): the day after a settled night, whether they watched it. */
export const movieNightWatchedSchema = z.object({
  /** The evening it was for, in London. */
  day: z.string().regex(/^\d{4}-\d{2}-\d{2}$/),
  /** Whether it is still the reader's to say, and whether only for themselves: nobody else was in,
   *  or somebody has already answered for themselves alone. */
  asked: z.boolean(),
  justYou: z.boolean().default(false),
  /** Whether the reader watched it; null while nobody has said, and for somebody who was not in. */
  you: z.boolean().nullable().default(null),
  canUndo: z.boolean().default(false),
  /** Who watched it. */
  by: z.array(movieNightPersonSchema).default([]),
  /** The reader's own viewing, for their stars: only on the night's own page. */
  viewing: z.object({
    id: z.string().uuid(),
    rating: z.number().min(0.5).max(5).nullable().default(null),
  }).nullable().default(null),
})

/** AE10 (#355), proposal C: someone in the night — how many films they have added, never
 *  which, and whether they have it open now. Defaulted for an answer cached before AE10. */
export const movieNightParticipantSchema = movieNightPersonSchema.extend({
  invited: z.boolean(),
  added: z.number().int().nonnegative().default(0),
  lastSeen: z.string().nullable().default(null),
  choosingNow: z.boolean().default(false),
  /** AL3 (#422): whether they have been told, until they have opened the night. Once a film is
   *  settled on (AL4), whether somebody who is in has been told of that. */
  told: toldSchema.nullable().default(null),
  /** AL4 (#422): whether a match needs them: they started the night, opened it or picked, and can
   *  make it. Before AL4 it needed everyone on the night, so that is what an older answer means. */
  isIn: z.boolean().default(true),
  /** When they finished picking; null while they are choosing. */
  doneAt: z.string().nullable().default(null),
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
  /** Batch X12a: the film at the head of the night, so one opened from "It's a match" shows it:
   *  the one settled on, or the latest everyone who is in agrees on. Null while there is neither. */
  match: movieNightMatchSchema.nullable().default(null),
  /** AL4 (#422), on the night's own page: every film everyone who is in has picked, the latest
   *  first. Defaulted, as the rest are, for an answer from before AL4. */
  matches: z.array(movieNightMatchSchema).default([]),
  /** The films that came closest, only once everyone who is in has finished with nothing agreed:
   *  nobody's picks are told before that (#186). Empty when nobody picked one. */
  closest: z.array(movieNightClosestSchema).nullable().default(null),
  settled: movieNightSettledSchema.nullable().default(null),
  /** Titles you picked and were told were a match, which no longer are. */
  lapsed: z.array(z.string()).default([]),
  /** Once you have finished picking: why word of a match would not reach your phone as it happens
   *  (#429). Null when it would. */
  notToldBecause: whyNotToldSchema.nullable().default(null),
  /** AL5 (#422): null until the evening it was for has gone, and for a night that settled on
   *  nothing or was called off. */
  watched: movieNightWatchedSchema.nullable().default(null),
})

export const movieNightSessionListSchema = z.object({
  items: z.array(movieNightSessionSchema),
  total: z.number().int().nonnegative(),
  /** AE10 (#355), proposal A: who a new night can be sent to as it starts. */
  people: z.array(movieNightPersonSchema).default([]),
})

/** Who else in the session has seen a film, and when — Batch S7.
 *
 *  **Everyone except the person asking.** "Have I seen it" is on the film's own page;
 *  what a card needs to say is whether the people you are choosing with have. */
export const watchedBySchema = z.object({
  personName: z.string().min(1),
  watchedAt: z.string(),
})

/** One film on tonight's shortlist.
 *
 *  **Batch S7 made this a suggestion rather than a deal from a private deck.** `movieId`
 *  is null for a film outside the Archive — those can be suggested now, and carry their
 *  own title and poster because there is no `movies` row to read them from. */
export const movieNightCandidateSchema = z.object({
  suggestionId: z.string().uuid(),
  movieId: z.string().uuid().nullable(),
  tmdbId: z.number().int().nullable(),
  title: z.string().min(1),
  year: z.number().int().nullable(),
  posterPath: z.string().nullable(),
  overview: z.string().nullable(),
  runtimeMinutes: z.number().int().nullable(),
  genres: z.array(z.string()),
  cast: z.array(z.string()),
  /** Null for the films the session was seeded with — nobody suggested those. */
  suggestedBy: z.string().nullable(),
  /** AL2 (#422): whose idea it is, so the list says "Your idea" to them. Defaulted for an
   *  answer from before AL2. */
  suggestedById: z.string().uuid().nullable().default(null),
  suggestedAt: z.string().nullable().default(null),
  people: z.array(z.object({
    personId: z.string().uuid(),
    personName: z.string(),
    lastWatchedAt: z.string().nullable(),
    personalRating: z.number().min(0.5).max(5).nullable(),
  })).default([]),
  locations: z.array(movieNightPlaceSchema).default([]),
  imdbId: z.string().nullable().default(null),
  imdbRating: z.number().min(0).max(10).nullable().default(null),
  imdbVotes: z.number().int().nonnegative().nullable().default(null),
  imdbCheckedAt: z.string().nullable().default(null),
  streamingLink: z.string().nullable().default(null),
  streamingOn: z.array(z.string()),
  watchedBy: z.array(watchedBySchema),
  /** The caller's own swipe. **Only ever the caller's**: a movie night where each person
   *  can see the other's votes before deciding is not the same game. */
  myVote: z.boolean().nullable(),
  /** AE10 (#355), proposal B: why a film the night dealt is on it — someone in the night
   *  rated it 4½ or 5, or it is in nobody's diary. Null for a film somebody put forward. */
  dealtAs: z.enum(['worthARewatch', 'inNeitherDiary']).nullable().default(null),
})

export const movieNightCandidateListSchema = z.object({
  items: z.array(movieNightCandidateSchema),
  total: z.number().int().nonnegative(),
  /** AL2 (#422): the card of the film just added; null when the list is only read. */
  addedId: z.string().uuid().nullable().default(null),
})

export const movieNightVoteResultSchema = z.object({
  recorded: z.boolean(),
  /** Non-null only on the swipe that *completes* a match. */
  match: movieNightMatchSchema.nullable(),
})

export type MovieNightSession = z.infer<typeof movieNightSessionSchema>
export type MovieNightPerson = z.infer<typeof movieNightPersonSchema>
export type MovieNightSessionList = z.infer<typeof movieNightSessionListSchema>
export type MovieNightCandidate = z.infer<typeof movieNightCandidateSchema>
export type MovieNightCandidateList = z.infer<typeof movieNightCandidateListSchema>
export type MovieNightWatchedBy = z.infer<typeof watchedBySchema>
export type MovieNightMatch = z.infer<typeof movieNightMatchSchema>
export type MovieNightParticipant = z.infer<typeof movieNightParticipantSchema>
export type MovieNightPlace = z.infer<typeof movieNightPlaceSchema>
export type MovieNightVoteResult = z.infer<typeof movieNightVoteResultSchema>
export type MovieNightSettled = z.infer<typeof movieNightSettledSchema>
export type MovieNightClosest = z.infer<typeof movieNightClosestSchema>
export type MovieNightWatched = z.infer<typeof movieNightWatchedSchema>
