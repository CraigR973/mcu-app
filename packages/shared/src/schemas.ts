import { z } from 'zod'

// Shared response schemas land with their endpoints. Health is the only Batch 1
// application endpoint; domain schemas arrive with the read surface in Batch 5.
export const healthResponseSchema = z.object({
  status: z.literal('ok'),
  commitSha: z.string().min(1),
})

// ---------------------------------------------------------------------------
// Auth (Batch 3)
//
// Schemas ship with their endpoint. A schema added later never gets added
// (`DECISIONS.md` #6), so every auth response the web app reads is parsed here.
// ---------------------------------------------------------------------------

/** AJ1 (#411): `member` browses and keeps their own things; `viewer` (Mark) has full access. */
export const userRoleSchema = z.enum(['admin', 'viewer', 'member'])

export const tokenPairSchema = z.object({
  accessToken: z.string().min(1),
  refreshToken: z.string().min(1),
  tokenType: z.literal('bearer'),
  expiresIn: z.number().int().positive(),
})

export const profileResponseSchema = z.object({
  id: z.string().uuid(),
  displayName: z.string().min(1),
  role: userRoleSchema,
  // False for a profile seeded with `pin_hash = NULL` — no credential yet, which is
  // not the same as a blank one.
  hasPin: z.boolean(),
  // Batch 9. A boolean on the wire though the column is a timestamp: the client's only
  // question is whether to show the wizard.
  onboardingCompleted: z.boolean(),
})

export const apiErrorSchema = z.object({
  detail: z.string().optional(),
  error: z.string().optional(),
})

// ---------------------------------------------------------------------------
// Collection read + identify surface (Batch 5)
// ---------------------------------------------------------------------------

export const genreSchema = z.object({
  id: z.number().int().positive(),
  name: z.string().min(1),
})

export const castMemberSchema = z.object({
  personName: z.string().min(1),
  tmdbPersonId: z.number().int().positive().nullable(),
  characterName: z.string().nullable(),
  profilePath: z.string().nullable(),
})

export const crewMemberSchema = z.object({
  personName: z.string().min(1),
  tmdbPersonId: z.number().int().positive().nullable(),
  role: z.enum(['director', 'writer', 'producer', 'composer']),
})

export const locationSchema = z.object({
  section: z.string().nullable(),
  shelf: z.string().nullable(),
  // Composed by the API so all three collection views say "Front 2nd" identically.
  label: z.string().min(1),
})

export const movieListItemSchema = z.object({
  id: z.string().uuid(),
  title: z.string().min(1),
  originalTitle: z.string().nullable(),
  year: z.number().int().nullable(),
  posterPath: z.string().nullable(),
  backdropPath: z.string().nullable(),
  tmdbRating: z.number().min(0).max(10).nullable(),
  runtimeMinutes: z.number().int().nonnegative().nullable(),
  bestFormatOwned: z.string().nullable(),
  bestHdrOwned: z.string().nullable(),
  bestAudioOwned: z.string().nullable(),
  /** Matched to a TMDB film or, since Batch Y3, a TMDB series. */
  identified: z.boolean(),
  /** Mark, 15 Oct — set aside as a TV series or as not a film (Batch T9). Since Batch Y3 a
   *  series set aside is identified as one, so a title needs identifying when it is not
   *  identified and not set aside as `not_film`. Defaulted, as `lastWatchedAt` is, so a list
   *  cached offline before it still parses. */
  setAsideAs: z.enum(['tv', 'not_film']).nullable().default(null),
  /** Batch Y3 — `film`, `tv` for a series, or `other`; moved here from the detail so a card
   *  can say "TV series". Defaulted for an older cached list. */
  mediaType: z.string().nullable().default(null),
  // Non-negative, as the API has been since Batch 29: a film whose only disc was sold keeps
  // its page and its history with zero copies. `positive()` turned that page into a parse
  // error — reachable from Batch T2's search, which links to films with no disc.
  copyCount: z.number().int().nonnegative(),
  locations: z.array(locationSchema),
  watched: z.boolean(),
  /** Batch T2 — the requesting person's latest watch, as `YYYY-MM-DD`. Defaulted rather
   *  than required because the service worker serves cached API responses offline, and a
   *  response cached before this field existed must still parse. */
  lastWatchedAt: z.string().nullable().default(null),
  /** Batch U2 — the distinct editions of the film's owned copies ("SteelBook", "Masters of
   *  Cinema"); empty when none records one. Defaulted, as `lastWatchedAt` is: a list cached
   *  offline before editions existed must still parse. */
  editions: z.array(z.string()).default([]),
  /** Batch Y4 — the film has an open identification doubt, which the Archive's "In doubt"
   *  filter lists and a card says. Optional, as #205 explains: an older cached list lacks it. */
  inDoubt: z.boolean().optional(),
})

export const moviePageSchema = z.object({
  items: z.array(movieListItemSchema),
  totalMovies: z.number().int().nonnegative(),
  totalItems: z.number().int().nonnegative(),
  page: z.number().int().positive(),
  perPage: z.number().int().positive(),
  pages: z.number().int().nonnegative(),
})

// ---------------------------------------------------------------------------
// A film's reviews (Batch V9, #228, #241): Blu-ray.com's and AVForums', found with Brave
// ---------------------------------------------------------------------------

/** One score under the site's own heading: "Movie", "Video 4K", "Overall". */
export const reviewScoreSchema = z.object({
  heading: z.string().min(1),
  score: z.number().positive().max(10),
})

/** A site's review of a film: a link, Brave's one-line description, and Blu-ray.com's
 *  scores once read. AVForums' never are: it forbids apps reading its pages (#241), and
 *  `note` says so. */
export const filmReviewSchema = z.object({
  site: z.enum(['bluray_com', 'avforums']),
  siteName: z.string().min(1),
  url: z.string().url(),
  formatCode: z.string().nullable(),
  title: z.string().nullable(),
  description: z.string().nullable(),
  scores: z.array(reviewScoreSchema),
  overall: z.number().positive().nullable(),
  outOf: z.number().int().positive().nullable(),
  scoresReadAt: z.string().nullable(),
  note: z.string().nullable(),
})

/** What the film page says while a doubt about its identification is open — Batch X9 — and,
 *  since Batch Y4, what either person needs to settle it there. The Y4 fields are optional, as
 *  #205 explains, so a response from before them parses as it did. */
export const identificationDoubtSchema = z.object({
  note: z.string(),
  source: z.enum(['recheck', 'specs', 'review']),
  raisedAt: z.string(),
  doubtId: z.string().uuid().nullable().optional(),
  /** The copy the doubt names, while it is still one of the film's, and how it reads. */
  collectionItemId: z.string().uuid().nullable().optional(),
  copyLabel: z.string().nullable().optional(),
  evidence: z.array(z.string()).optional(),
  /** The film T9 proposes, when it proposes one. */
  proposedTmdbId: z.number().int().nullable().optional(),
  proposedTitle: z.string().nullable().optional(),
  proposedYear: z.number().int().nullable().optional(),
  /** Batch Y5: the title the doubt was raised from, which "Move only this copy" searches. */
  searchHint: z.string().nullable().optional(),
})

export const movieDetailSchema = movieListItemSchema.extend({
  imdbId: z.string().nullable(),
  overview: z.string().nullable(),
  tagline: z.string().nullable(),
  genres: z.array(genreSchema),
  cast: z.array(castMemberSchema),
  crew: z.array(crewMemberSchema),
  trailerKey: z.string().nullable(),
  letterboxdSlug: z.string().nullable(),
  /** Batch V9. Defaulted, so the page parses an API without it yet. */
  reviews: z.array(filmReviewSchema).default([]),
  /** Batch X9: set while a doubt about the film's identification is open. Optional, so the
   *  page parses an API without it yet. Since Batch Y4, the oldest of `identificationDoubts`. */
  identificationDoubt: identificationDoubtSchema.nullable().optional(),
  /** Batch Y4: every open doubt about the film, oldest first, each settled on the page.
   *  Optional, as #205 explains. */
  identificationDoubts: z.array(identificationDoubtSchema).optional(),
})

/** How a disc's value as a used copy was reached — Batch X6 (`DECISIONS.md` #256). `used`:
 *  the median of its used listings. `new_scaled`: New's median times the used-to-New factor
 *  measured for its format, because used listings were too few. */
export const valueBasisSchema = z.enum(['used', 'used_quartile', 'new_scaled', 'sales'])

/** Batch T6 — a disc's stored value: its film, on the format it is valued as, as a used copy
 *  at eBay asking prices since Batch X6. `price` is null when too few listings matched, which
 *  is an answer (too few to say), not a missing value. */
export const copyValuationSchema = z.object({
  formatCode: z.string().min(1),
  status: z.enum(['priced', 'not_priced']),
  price: z.string().nullable(),
  currency: z.string().min(1),
  sampleSize: z.number().int().nonnegative(),
  conditionLabel: z.string().nullable(),
  checkedAt: z.string(),
  basis: z.string().min(1),
  minSample: z.number().int().positive(),
  /** Batch X6. Null when not priced. `factor` only on `new_scaled`; `low`–`high` is the range
   *  of the listings the value rests on, before any factor. */
  valueBasis: valueBasisSchema.nullable(),
  factor: z.string().nullable(),
  low: z.string().nullable(),
  high: z.string().nullable(),
  /** Both groups' sizes, so "not priced" can say what eBay had. */
  usedCount: z.number().int().nonnegative(),
  newCount: z.number().int().nonnegative(),
  /** "as used copies": the words shown beside the value. */
  valuedAs: z.string().min(1),
  /** Batch V8. eBay's own sold listings for the same search, opened in the person's
   *  browser. Defaulted so a page served before the API carries it still parses. */
  soldListingsUrl: z.string().min(1).nullable().default(null),
})

/** How the spec job inferred a copy's edition from its Blu-ray.com page — Batch X9. */
export const editionSourceSchema = z.enum(['only_uk_edition', 'chosen', 'pasted'])

export const collectionCopySchema = z.object({
  id: z.string().uuid(),
  formats: z.array(z.string()),
  location: z.string().nullable(),
  section: z.string().nullable(),
  shelf: z.string().nullable(),
  subCategory: z.string().nullable(),
  /** Batch U2 — which edition this disc is. Defaulted: copies cached before it have none. */
  edition: z.string().nullable().default(null),
  /** Batch X9 (CT46-05): set while the edition is the spec job's guess, so the page says
   *  "probably". Optional, so the page reads an API without it yet. */
  editionSource: editionSourceSchema.nullable().optional(),
  notes: z.string().nullable(),
  purchasePrice: z.string().nullable(),
  purchaseSource: z.string().nullable(),
  purchaseDate: z.string().nullable(),
  condition: z.string().nullable(),
  hasPlaybackIssues: z.boolean(),
  playbackNotes: z.string().nullable(),
  videoSpecs: z.record(z.string(), z.unknown()).nullable(),
  audioSpecs: z.array(z.record(z.string(), z.unknown())).nullable(),
  specialFeatures: z.array(z.string()).nullable(),
  regionCode: z.string().nullable(),
  releaseLabel: z.string().nullable(),
  listingStatus: z.string(),
  /** Batch 29 §4.2/§4.4. Null until the disc is listed. `listingPrice` is what it was
   *  advertised at — kept through the sale, so a sold disc records what it fetched
   *  rather than only that it went. */
  ebayListingUrl: z.string().nullable(),
  listingPrice: z.string().nullable(),
  // Batch 8: the version an edit is based on. Sent back as `baseUpdatedAt` so a queued
  // offline edit cannot overwrite a change made after it.
  updatedAt: z.string(),
  /** Batch T6. Defaulted, as #205 explains: copies cached offline before T6 have none.
   *  Batch X6: a value cached before it (no `valuedAs`) was a new copy's price, so it reads
   *  as not valued yet, as the API now treats it. */
  valuation: z
    .preprocess(
      (value) => (value && typeof value === 'object' && !('valuedAs' in value) ? null : value),
      copyValuationSchema.nullable(),
    )
    .default(null),
  memberPrices: z.object({
    paid: z.string().nullable(),
    estimatedValue: z.string().nullable(),
    currency: z.string().min(1),
  }).nullable().optional(),
})

export const collectionCopiesSchema = z.array(collectionCopySchema)

export const searchResponseSchema = z.object({
  items: z.array(movieListItemSchema),
  query: z.string(),
  total: z.number().int().nonnegative(),
})

export const candidateSchema = z.object({
  tmdbId: z.number().int().positive(),
  /** Batch Y3: a TMDB series is offered beside the films. `tmdbId` is in that index. */
  mediaType: z.enum(['film', 'tv']).default('film'),
  title: z.string().min(1),
  year: z.number().int().nullable(),
  overview: z.string(),
  posterPath: z.string().nullable(),
  confidence: z.number().min(0).max(1),
  titleSimilarity: z.number().min(0).max(1),
})

export const candidateListSchema = z.object({
  movieId: z.string().uuid(),
  title: z.string().min(1),
  query: z.string().min(1),
  candidates: z.array(candidateSchema).max(5),
  /** Batch Y3: TMDB's series for the same search, best first. */
  seriesCandidates: z.array(candidateSchema).max(5).default([]),
})

// ---------------------------------------------------------------------------
// Location facets and watch log (Batch 6)
// ---------------------------------------------------------------------------

export const shelfFacetSchema = z.object({
  shelf: z.string().min(1),
  /** 14 Oct. How a picker names it: "2nd shelf", or "Left hand side" for the Lounge.
   *  Optional, as #205 explains: an older cached response has no such field. */
  label: z.string().min(1).optional(),
  movieCount: z.number().int().nonnegative(),
  itemCount: z.number().int().nonnegative(),
})

export const sectionFacetSchema = z.object({
  section: z.string().min(1),
  movieCount: z.number().int().nonnegative(),
  itemCount: z.number().int().nonnegative(),
  shelves: z.array(shelfFacetSchema),
  /** 14 Oct. What `shelves` are called there: "shelf", or "side" for the Lounge. Missing
   *  from an older cached answer (#205), which means "shelf". */
  shelfNoun: z.string().min(1).optional(),
})

export const decadeFacetSchema = z.object({
  decade: z.number().int(),
  movieCount: z.number().int().nonnegative(),
})

export const collectionFacetsSchema = z.object({
  sections: z.array(sectionFacetSchema),
  unsectionedItemCount: z.number().int().nonnegative(),
  decades: z.array(decadeFacetSchema),
  undatedMovieCount: z.number().int().nonnegative(),
  /** Batch T7. The spec filters hide while this is 0. Defaulted, as #205 explains. */
  discsWithSpecs: z.number().int().nonnegative().default(0),
  /** Batch V4. Every section, populated or not, for the copy form's picker: a new place has
   *  no disc until the first is moved there. The filter bar keeps reading `sections`.
   *  Defaulted, as #205 explains: an older cached response has no such field. */
  allSections: z.array(z.string().min(1)).default([]),
  /** 14 Oct, Mark's request. Films the Archive's "Still to identify" filter would list; the
   *  filter hides at 0. Optional, as #205 explains. */
  toIdentifyMovieCount: z.number().int().nonnegative().optional(),
  /** Batch Y4. Films the Archive's "In doubt" filter would list; the choice hides at 0.
   *  Optional, as #205 explains. */
  inDoubtMovieCount: z.number().int().nonnegative().optional(),
})

export const watchLogEntrySchema = z.object({
  id: z.string().uuid(),
  movieId: z.string().uuid(),
  movieTitle: z.string().min(1),
  posterPath: z.string().nullable(),
  watchedAt: z.string(),
  isRewatch: z.boolean(),
  // §3.7's half-star scale, deliberately not TMDB's 0–10.
  personalRating: z.number().min(0.5).max(5).nullable(),
  review: z.string().nullable(),
})

export const watchLogPageSchema = z.object({
  items: z.array(watchLogEntrySchema),
  total: z.number().int().nonnegative(),
  page: z.number().int().positive(),
  perPage: z.number().int().positive(),
  pages: z.number().int().nonnegative(),
})

// ---------------------------------------------------------------------------
// On-this-day memories and rewatch suggestions (Batch 37)
// ---------------------------------------------------------------------------

export const onThisDayMemorySchema = z.object({
  id: z.string().uuid(),
  movieId: z.string().uuid(),
  movieTitle: z.string().min(1),
  posterPath: z.string().nullable(),
  watchedAt: z.string(),
  yearsAgo: z.number().int().positive(),
  personalRating: z.number().min(0.5).max(5).nullable(),
})

export const onThisDayMemoriesSchema = z.array(onThisDayMemorySchema)

export const rewatchSuggestionSchema = z.object({
  movieId: z.string().uuid(),
  movieTitle: z.string().min(1),
  posterPath: z.string().nullable(),
  lastWatchedAt: z.string(),
  personalRating: z.number().min(0.5).max(5),
})

export const rewatchSuggestionsSchema = z.array(rewatchSuggestionSchema)

// ---------------------------------------------------------------------------
// Home's Highlights (Batch V5, #228: "a mix of all")
// ---------------------------------------------------------------------------

/** One person's rating of a film: their highest, as "Worth a rewatch" reads it. */
export const highlightRatingSchema = z.object({
  personName: z.string().min(1),
  rating: z.number().min(0.5).max(5),
})

export const topRatedFilmSchema = z.object({
  movieId: z.string().uuid(),
  title: z.string().min(1),
  year: z.number().int().nullable(),
  posterPath: z.string().nullable(),
  ratings: z.array(highlightRatingSchema),
})

/** Films on the shelf rated 4½ or 5, and whose ratings those are: only Craig rates (#159). */
export const topRatedRowSchema = z.object({
  items: z.array(topRatedFilmSchema),
  ratedBy: z.array(z.string()),
  notRatedBy: z.array(z.string()),
})

export const personViewingsSchema = z.object({
  personName: z.string().min(1),
  viewings: z.number().int().positive(),
  /** AE9 (#355): whose page the name opens. */
  personId: z.string().uuid().nullable().default(null),
})

/** A film watched twice or more, across both diaries. */
export const rewatchedFilmSchema = z.object({
  movieId: z.string().uuid(),
  title: z.string().min(1),
  year: z.number().int().nullable(),
  posterPath: z.string().nullable(),
  viewings: z.number().int().min(2),
  byPerson: z.array(personViewingsSchema),
})

/** An owned film and format at its stored value, with the basis the value rests on. */
export const valuableDiscSchema = z.object({
  movieId: z.string().uuid(),
  title: z.string().min(1),
  year: z.number().int().nullable(),
  posterPath: z.string().nullable(),
  formatCode: z.string().min(1),
  price: z.string().min(1),
  currency: z.string().min(1),
  basis: z.string().min(1),
  sampleSize: z.number().int().nonnegative(),
  /** Batch X6: how the value was reached, and the range of the listings behind it.
   *  Defaulted, as #205 explains: Home's rows cached offline before X6 have none. */
  valueBasis: valueBasisSchema.nullable().default(null),
  factor: z.string().nullable().default(null),
  low: z.string().min(1).nullable().default(null),
  high: z.string().min(1).nullable().default(null),
  valuedAs: z.string().min(1).nullable().default(null),
  checkedAt: z.string(),
  copies: z.number().int().positive(),
})

/** An owned film by its Blu-ray.com review's Overall, on a format on the shelf (Batch V9). */
export const bestReviewedFilmSchema = z.object({
  movieId: z.string().uuid(),
  title: z.string().min(1),
  year: z.number().int().nullable(),
  posterPath: z.string().nullable(),
  overall: z.number().positive().max(10),
  outOf: z.number().int().positive(),
  formatCode: z.string().nullable(),
  strength: z.string().min(1).default('the disc'),
  scores: z.array(z.object({ heading: z.string().min(1), score: z.number().positive() })).default([]),
})

/** A film by its newest owned copy added in the app, and who added it — AE2 (#355). */
export const recentlyAddedFilmSchema = z.object({
  movieId: z.string().uuid(),
  title: z.string().min(1),
  year: z.number().int().nullable(),
  posterPath: z.string().nullable(),
  /** Null when the profile that added it has gone. */
  addedBy: z.string().min(1).nullable(),
  addedAt: z.string(),
  formats: z.array(z.string().min(1)),
})

export const highlightsSchema = z.object({
  topRated: topRatedRowSchema,
  mostRewatched: z.array(rewatchedFilmSchema),
  mostValuable: z.array(valuableDiscSchema),
  /** Batch V9. Defaulted, so the panel parses an API without it yet. */
  bestReviewed: z.array(bestReviewedFilmSchema).default([]),
  /** AE2. Defaulted, so Home parses an API, or a response cached offline, from before it. */
  recentlyAdded: z.array(recentlyAddedFilmSchema).default([]),
})

export type UserRole = z.infer<typeof userRoleSchema>
export type Highlights = z.infer<typeof highlightsSchema>
export type RecentlyAddedFilm = z.infer<typeof recentlyAddedFilmSchema>
export type TopRatedFilm = z.infer<typeof topRatedFilmSchema>
export type RewatchedFilm = z.infer<typeof rewatchedFilmSchema>
export type ValuableDisc = z.infer<typeof valuableDiscSchema>
export type BestReviewedFilm = z.infer<typeof bestReviewedFilmSchema>
export type FilmReview = z.infer<typeof filmReviewSchema>
export type ReviewScore = z.infer<typeof reviewScoreSchema>
export type TokenPair = z.infer<typeof tokenPairSchema>
export type ProfileResponse = z.infer<typeof profileResponseSchema>
export type Genre = z.infer<typeof genreSchema>
export type CastMember = z.infer<typeof castMemberSchema>
export type CrewMember = z.infer<typeof crewMemberSchema>
export type MovieListItem = z.infer<typeof movieListItemSchema>
export type MoviePage = z.infer<typeof moviePageSchema>
export type MovieDetail = z.infer<typeof movieDetailSchema>
export type CollectionCopy = z.infer<typeof collectionCopySchema>
export type EditionSource = z.infer<typeof editionSourceSchema>
export type SearchResponse = z.infer<typeof searchResponseSchema>
export type Candidate = z.infer<typeof candidateSchema>
export type CandidateList = z.infer<typeof candidateListSchema>
export type MovieLocation = z.infer<typeof locationSchema>
export type ShelfFacet = z.infer<typeof shelfFacetSchema>
export type SectionFacet = z.infer<typeof sectionFacetSchema>
export type DecadeFacet = z.infer<typeof decadeFacetSchema>
export type CollectionFacets = z.infer<typeof collectionFacetsSchema>
export type WatchLogEntry = z.infer<typeof watchLogEntrySchema>
export type WatchLogPage = z.infer<typeof watchLogPageSchema>
export type OnThisDayMemory = z.infer<typeof onThisDayMemorySchema>
export type RewatchSuggestion = z.infer<typeof rewatchSuggestionSchema>

// ---------------------------------------------------------------------------
// Write surface (Batch 7) — §3.1, §3.2, §3.5, §3.11
//
// Admin-only, every one of them. Schemas ship with their endpoint, so the add
// form, the trash and the audit log are all parsed rather than cast.
// ---------------------------------------------------------------------------

/** The vocabularies the API enforces. Mirrored here so a form cannot offer a value a
 *  CHECK constraint would then reject. */
export const conditionSchema = z.enum(['new', 'like_new', 'good', 'acceptable', 'damaged'])
export const formatCodeSchema = z.enum(['4k_uhd', 'blu_ray', 'dvd', 'download'])
export const duplicateReasonSchema = z.enum(['another_copy', 'upgrade'])
export const auditActionSchema = z.enum(['create', 'update', 'delete', 'restore', 'bulk_import'])

export const collectionItemSchema = z.object({
  id: z.string().uuid(),
  movieId: z.string().uuid(),
  movieTitle: z.string().min(1),
  formats: z.array(z.string()),
  location: z.string().nullable(),
  section: z.string().nullable(),
  shelf: z.string().nullable(),
  // Composed server-side, like `locationSchema.label`, so every surface says it identically.
  locationLabel: z.string().min(1),
  subCategory: z.string().nullable(),
  /** Batch U2. Defaulted, like the copies' own. */
  edition: z.string().nullable().default(null),
  /** Batch X9: as the copies' own. */
  editionSource: editionSourceSchema.nullable().optional(),
  notes: z.string().nullable(),
  condition: z.string().nullable(),
  conditionUpdatedAt: z.string().nullable(),
  hasPlaybackIssues: z.boolean(),
  playbackNotes: z.string().nullable(),
  // A string, not a number: a price is money and must not round-trip through a float.
  purchasePrice: z.string().nullable(),
  purchaseSource: z.string().nullable(),
  purchaseDate: z.string().nullable(),
  listingStatus: z.string(),
  /** Batch 29 §4.2/§4.4. Null until the disc is listed. `listingPrice` is what it was
   *  advertised at — kept through the sale, so a sold disc records what it fetched
   *  rather than only that it went. */
  ebayListingUrl: z.string().nullable(),
  listingPrice: z.string().nullable(),
  updatedAt: z.string(),
  deletedAt: z.string().nullable(),
})

/** Batch Y2 (`DECISIONS.md` #265): what happened to each disc a move named. */
export const collectionMoveStatusSchema = z.enum(['moved', 'unchanged', 'stale', 'not_found'])

export const collectionMoveResultSchema = z.object({
  itemId: z.string().uuid(),
  status: collectionMoveStatusSchema,
  /** The disc as it now stands; for `stale`, where it actually is. Null for `not_found`. */
  item: collectionItemSchema.nullable(),
})

export const collectionMoveResponseSchema = z.object({
  results: z.array(collectionMoveResultSchema),
  moved: z.number().int().nonnegative(),
})

export const existingCopySchema = z.object({
  id: z.string().uuid(),
  formats: z.array(z.string()),
  locationLabel: z.string().min(1),
  condition: z.string().nullable(),
})

export const duplicateCheckSchema = z.object({
  movieId: z.string().uuid().nullable(),
  movieTitle: z.string().nullable(),
  isDuplicate: z.boolean(),
  existingCopies: z.array(existingCopySchema),
  // Decided by the API against the same format ranking the database enforces, rather
  // than re-derived here where it could disagree with `bestFormatOwned`.
  isUpgrade: z.boolean(),
  bestFormatOwned: z.string().nullable(),
  // Batch X10 (#280): what a film's id cannot see. The owned copy this disc's barcode is
  // already on, which makes the add a duplicate whichever film it is; and an unidentified
  // owned film this may be, which is only a warning. Defaulted, so an API from before X10
  // still parses.
  barcodeCopy: z
    .object({
      id: z.string().uuid(),
      movieId: z.string().uuid(),
      movieTitle: z.string().min(1),
      formats: z.array(z.string()),
      locationLabel: z.string().min(1),
    })
    .nullable()
    .default(null),
  maybeOwned: z.object({ movieId: z.string().uuid(), title: z.string().min(1) }).nullable().default(null),
})

export const tmdbSearchResultSchema = z.object({
  tmdbId: z.number().int().positive(),
  title: z.string().min(1),
  year: z.number().int().nullable(),
  overview: z.string(),
  posterPath: z.string().nullable(),
  inCollection: z.boolean(),
  movieId: z.string().uuid().nullable(),
  /** Batch Y5: `tv` for an entry of `series`, whose `tmdbId` is the series' own. Optional
   *  (#205); absent is a film. */
  mediaType: z.enum(['film', 'tv']).optional(),
})

export const tmdbSearchResponseSchema = z.object({
  query: z.string(),
  /** Films only. */
  results: z.array(tmdbSearchResultSchema),
  /** Batch Y5: TMDB's series for the same words, apart from the films. Optional (#205). */
  series: z.array(tmdbSearchResultSchema).optional(),
})

export const trashItemSchema = z.object({
  id: z.string().uuid(),
  targetTable: z.string().min(1),
  movieId: z.string().uuid(),
  movieTitle: z.string().min(1),
  posterPath: z.string().nullable(),
  formats: z.array(z.string()),
  locationLabel: z.string().min(1),
  deletedAt: z.string(),
})

export const trashPageSchema = z.object({
  items: z.array(trashItemSchema),
  total: z.number().int().nonnegative(),
  page: z.number().int().positive(),
  perPage: z.number().int().positive(),
  pages: z.number().int().nonnegative(),
})

/** One field's movement, as `diff_snapshots` writes it. The values are deliberately
 *  `unknown`: a diff spans booleans, strings, arrays and nulls, and pretending
 *  otherwise would make the schema reject a correct row. */
export const auditFieldChangeSchema = z.object({
  from: z.unknown(),
  to: z.unknown(),
})

export const auditEntrySchema = z.object({
  id: z.string().uuid(),
  actorId: z.string().uuid().nullable(),
  // Null when the profile is gone. The row outlives it (`DECISIONS.md` #5), so the log
  // still says what happened even when it can no longer say who.
  actorName: z.string().nullable(),
  actionType: auditActionSchema,
  targetTable: z.string().min(1),
  targetId: z.string().min(1),
  changes: z.record(z.string(), z.unknown()).nullable(),
  createdAt: z.string(),
})

export const auditPageSchema = z.object({
  items: z.array(auditEntrySchema),
  total: z.number().int().nonnegative(),
  page: z.number().int().positive(),
  perPage: z.number().int().positive(),
  pages: z.number().int().nonnegative(),
})

export type Condition = z.infer<typeof conditionSchema>
export type FormatCode = z.infer<typeof formatCodeSchema>
export type DuplicateReason = z.infer<typeof duplicateReasonSchema>
export type AuditAction = z.infer<typeof auditActionSchema>
export type CollectionItem = z.infer<typeof collectionItemSchema>
export type CollectionMoveStatus = z.infer<typeof collectionMoveStatusSchema>
export type CollectionMoveResult = z.infer<typeof collectionMoveResultSchema>
export type CollectionMoveResponse = z.infer<typeof collectionMoveResponseSchema>
export type ExistingCopy = z.infer<typeof existingCopySchema>
export type DuplicateCheck = z.infer<typeof duplicateCheckSchema>
export type TmdbSearchResult = z.infer<typeof tmdbSearchResultSchema>
export type TmdbSearchResponse = z.infer<typeof tmdbSearchResponseSchema>
export type TrashItem = z.infer<typeof trashItemSchema>
export type TrashPage = z.infer<typeof trashPageSchema>
export type AuditFieldChange = z.infer<typeof auditFieldChangeSchema>
export type AuditEntry = z.infer<typeof auditEntrySchema>
export type AuditPage = z.infer<typeof auditPageSchema>

// ---------------------------------------------------------------------------
// Box sets and smart collections (Batch 12) — §11.3, §11.4, §11.5
//
// Schemas ship with their endpoint (`DECISIONS.md` #6). The filter vocabulary below
// is the one place the web app, the API's `SmartCollectionFilters` and `GET /movies`
// all have to agree; keeping it a real schema rather than `z.record(z.unknown())` is
// what makes a typo in a saved filter a parse error instead of a silently ignored key.
// ---------------------------------------------------------------------------

export const smartCollectionIconSchema = z.enum([
  'sparkles',
  'star',
  'heart',
  'clapperboard',
  'disc',
  'eye',
  'flame',
  'bookmark',
  'layers',
])

export const collectionSortSchema = z.enum(['title', 'year', 'rating'])
export const collectionSortOrderSchema = z.enum(['asc', 'desc'])

export const smartCollectionFiltersSchema = z.object({
  genreId: z.number().int().positive().nullable(),
  /** Batch Y5 — a TMDB keyword: Film Noir is 9807. Defaulted, as the runtimes are. */
  keywordId: z.number().int().positive().nullable().default(null),
  year: z.number().int().nullable(),
  format: z.string().nullable(),
  section: z.string().nullable(),
  shelf: z.string().nullable(),
  decadeFrom: z.number().int().nullable(),
  decadeTo: z.number().int().nullable(),
  minRating: z.number().min(0).max(10).nullable(),
  /** Batch T3 — minutes, inclusive. Defaulted rather than required, as `lastWatchedAt`
   *  is (#205): the service worker can serve a collection cached before these existed. */
  runtimeMin: z.number().int().positive().nullable().default(null),
  runtimeMax: z.number().int().positive().nullable().default(null),
  watched: z.boolean().nullable(),
})

export const smartCollectionSchema = z.object({
  id: z.string().uuid(),
  name: z.string().min(1),
  icon: smartCollectionIconSchema,
  filters: smartCollectionFiltersSchema,
  sortBy: collectionSortSchema,
  sortOrder: collectionSortOrderSchema,
  isPinned: z.boolean(),
  displayOrder: z.number().int().nonnegative(),
  createdAt: z.string(),
  updatedAt: z.string(),
})

export const smartCollectionListSchema = z.object({
  items: z.array(smartCollectionSchema),
  total: z.number().int().nonnegative(),
})

/** The same `items` shape as `moviePageSchema`, so the results page reuses the grid
 *  rather than growing a second card that renders the same film differently. */
export const smartCollectionResultsSchema = z.object({
  collection: smartCollectionSchema,
  items: z.array(movieListItemSchema),
  totalMovies: z.number().int().nonnegative(),
  totalItems: z.number().int().nonnegative(),
  page: z.number().int().positive(),
  perPage: z.number().int().positive(),
  pages: z.number().int().nonnegative(),
})

export const boxSetSchema = z.object({
  id: z.string().uuid(),
  name: z.string().min(1),
  label: z.string().nullable(),
  volumeNumber: z.number().int().positive().nullable(),
  seriesId: z.string().uuid().nullable(),
  seriesName: z.string().nullable(),
  expectedCount: z.number().int().positive().nullable(),
  posterUrl: z.string().nullable(),
  notes: z.string().nullable(),
  ownedCount: z.number().int().nonnegative(),
  /** Deliberately three-valued. `null` means nobody recorded how big the box is — not
   *  that it is incomplete, which would put a permanent red mark against every set an
   *  admin never filled in. */
  isComplete: z.boolean().nullable(),
  createdAt: z.string(),
  updatedAt: z.string(),
})

export const boxSetMemberSchema = z.object({
  collectionItemId: z.string().uuid(),
  movieId: z.string().uuid(),
  movieTitle: z.string().min(1),
  posterPath: z.string().nullable(),
  year: z.number().int().nullable(),
  formats: z.array(z.string()),
  locationLabel: z.string().min(1),
  discNumber: z.number().int().positive().nullable(),
})

export const boxSetDetailSchema = boxSetSchema.extend({
  items: z.array(boxSetMemberSchema),
  volumes: z.array(boxSetSchema),
})

export const boxSetListSchema = z.object({
  items: z.array(boxSetSchema),
  total: z.number().int().nonnegative(),
})

export type SmartCollectionIcon = z.infer<typeof smartCollectionIconSchema>
export type CollectionSort = z.infer<typeof collectionSortSchema>
export type CollectionSortOrder = z.infer<typeof collectionSortOrderSchema>
export type SmartCollectionFilters = z.infer<typeof smartCollectionFiltersSchema>
export type SmartCollection = z.infer<typeof smartCollectionSchema>
export type SmartCollectionList = z.infer<typeof smartCollectionListSchema>
export type SmartCollectionResults = z.infer<typeof smartCollectionResultsSchema>
export type BoxSet = z.infer<typeof boxSetSchema>
export type BoxSetMember = z.infer<typeof boxSetMemberSchema>
export type BoxSetDetail = z.infer<typeof boxSetDetailSchema>
export type BoxSetList = z.infer<typeof boxSetListSchema>

// ---------------------------------------------------------------------------
// Completion insights (Batch 13) — §3.15, §11.1, §11.2
// ---------------------------------------------------------------------------

export const completionSetTypeSchema = z.enum([
  'director',
  'actor',
  'franchise',
  'box_set',
  'award',
  'curated_list',
])

/** One film in a set. `movieId` is null exactly when the film is missing — a missing film
 *  has no row in this database, which is what "missing" means, so its title and poster
 *  come from the set's cached member list rather than from `movies`. */
export const completionFilmSchema = z.object({
  tmdbId: z.number().int().positive(),
  title: z.string().min(1),
  year: z.number().int().nullable(),
  posterPath: z.string().nullable(),
  owned: z.boolean(),
  movieId: z.string().uuid().nullable(),
  wanted: z.boolean().default(false),
  /** AE3: false for a missing film set not to count in this set. Defaulted for older answers. */
  counts: z.boolean().default(true),
})

export const completionSetSchema = z.object({
  id: z.string().uuid(),
  setType: completionSetTypeSchema,
  setKey: z.string().min(1),
  setName: z.string().min(1),
  ownedCount: z.number().int().nonnegative(),
  totalCount: z.number().int().nonnegative(),
  missingCount: z.number().int().nonnegative(),
  // Computed server-side so the bar's width and the "12 of 61" beside it cannot disagree.
  percentComplete: z.number().int().min(0).max(100),
  lastRefreshed: z.string().nullable(),
  personProfilePath: z.string().nullable().default(null),
  /** AE3: members set not to count, left out of the counts above. */
  excludedCount: z.number().int().nonnegative().default(0),
  /** AE3: the first few missing films that count, for Home's row to name. */
  missingFilms: z.array(completionFilmSchema).default([]),
})

export const completionSetDetailSchema = completionSetSchema.extend({
  films: z.array(completionFilmSchema),
})

export const completionInsightsSchema = z.object({
  items: z.array(completionSetSchema),
  total: z.number().int().nonnegative(),
  // The oldest `lastRefreshed` of any set: a page is only as current as its stalest row.
  oldestRefresh: z.string().nullable(),
})

export const completionRefreshSchema = z.object({
  created: z.number().int().nonnegative(),
  updated: z.number().int().nonnegative(),
  unchanged: z.number().int().nonnegative(),
  skipped: z.number().int().nonnegative(),
  total: z.number().int().nonnegative(),
  errors: z.array(z.string()),
  dryRun: z.boolean(),
})

export type CompletionSetType = z.infer<typeof completionSetTypeSchema>
export type CompletionFilm = z.infer<typeof completionFilmSchema>
export type CompletionSet = z.infer<typeof completionSetSchema>
export type CompletionSetDetail = z.infer<typeof completionSetDetailSchema>
export type CompletionInsights = z.infer<typeof completionInsightsSchema>
export type CompletionRefresh = z.infer<typeof completionRefreshSchema>

// ---------------------------------------------------------------------------
// Stats, activity and export (Batch 14) — §13.1–13.4
// ---------------------------------------------------------------------------

export const countSliceSchema = z.object({
  key: z.string().min(1),
  label: z.string().min(1),
  itemCount: z.number().int().nonnegative(),
  movieCount: z.number().int().nonnegative(),
})

export const decadeSliceSchema = z.object({
  decade: z.number().int(),
  label: z.string().min(1),
  movieCount: z.number().int().nonnegative(),
})

export const watchedFilmSchema = z.object({
  movieId: z.string().uuid(),
  title: z.string().min(1),
  posterPath: z.string().nullable(),
  watchCount: z.number().int().positive(),
  lastWatched: z.string().nullable(),
})

/** Money in integer pence. A running total built from floats drifts. */
export const spendPointSchema = z.object({
  month: z.string().min(1),
  spentCents: z.number().int(),
  cumulativeCents: z.number().int(),
  itemCount: z.number().int().nonnegative(),
})

export const statsSchema = z.object({
  totalMovies: z.number().int().nonnegative(),
  totalItems: z.number().int().nonnegative(),
  /** Of `totalItems`, the copies carrying the download format (Batch X12a). Defaulted for an
   *  API without it yet. */
  downloadCopies: z.number().int().nonnegative().default(0),
  // Missing on an older API during deployment; absence must never mean zero or be inferred.
  physicalCopies: z.number().int().nonnegative().optional(),
  physicalAndDownloadCopies: z.number().int().nonnegative().optional(),
  identifiedMovies: z.number().int().nonnegative(),
  watchedMovies: z.number().int().nonnegative(),
  // AB2: absence in an older response is unavailable coverage, never an invented zero.
  ownedWatchedMovies: z.number().int().nonnegative().optional(),
  formats: z.array(countSliceSchema),
  genres: z.array(countSliceSchema),
  decades: z.array(decadeSliceSchema),
  sections: z.array(countSliceSchema),
  mostWatched: z.array(watchedFilmSchema),
  spendOverTime: z.array(spendPointSchema),
  /** The denominator that lets an empty `spendOverTime` say *why* it is empty: no prices
   *  recorded, rather than nothing bought. */
  itemsWithPrice: z.number().int().nonnegative(),
})

export const activityKindSchema = z.enum(['added', 'watched', 'edited', 'removed', 'restored'])

export const activityEventSchema = z.object({
  id: z.string().min(1),
  kind: activityKindSchema,
  at: z.string(),
  actorName: z.string().nullable(),
  // Older offline activity answers carry names only.
  actorId: z.string().uuid().nullable().default(null),
  movieId: z.string().uuid().nullable(),
  movieTitle: z.string().nullable(),
  posterPath: z.string().nullable(),
  detail: z.string().nullable(),
})

export const activitySchema = z.object({
  items: z.array(activityEventSchema),
  total: z.number().int().nonnegative(),
})

export type CountSlice = z.infer<typeof countSliceSchema>
export type DecadeSlice = z.infer<typeof decadeSliceSchema>
export type WatchedFilm = z.infer<typeof watchedFilmSchema>
export type SpendPoint = z.infer<typeof spendPointSchema>
export type Stats = z.infer<typeof statsSchema>
export type ActivityKind = z.infer<typeof activityKindSchema>
export type ActivityEvent = z.infer<typeof activityEventSchema>
export type Activity = z.infer<typeof activitySchema>

// ---------------------------------------------------------------------------
// Trash, audit filters and lending (Batch 15) — §13.5, §13.6, §12.5
// ---------------------------------------------------------------------------

export const trashTableSchema = z.enum([
  'collection_items',
  'watch_log',
  'movies',
  'box_sets',
  // Batch 18. Batch 15 deliberately left these out rather than answering an empty page
  // for tables that did not exist; they exist now.
  'wanted_list',
  'retailers',
])

export const trashCountSchema = z.object({
  table: trashTableSchema,
  count: z.number().int().nonnegative(),
})

/** One deleted row, in a shape that reads the same whatever table it came from — so the
 *  trash is one list rather than four components maintaining one idea. */
export const trashRowSchema = z.object({
  id: z.string().uuid(),
  table: trashTableSchema,
  label: z.string().min(1),
  sublabel: z.string().nullable(),
  posterPath: z.string().nullable(),
  movieId: z.string().uuid().nullable(),
  deletedAt: z.string(),
})

export const trashListSchema = z.object({
  items: z.array(trashRowSchema),
  total: z.number().int().nonnegative(),
  page: z.number().int().positive(),
  perPage: z.number().int().positive(),
  pages: z.number().int().nonnegative(),
  counts: z.array(trashCountSchema),
})

export const purgePreviewSchema = z.object({
  table: trashTableSchema,
  olderThanDays: z.number().int().positive(),
  count: z.number().int().nonnegative(),
  dryRun: z.boolean(),
  deleted: z.number().int().nonnegative(),
})

export const loanSchema = z.object({
  id: z.string().uuid(),
  collectionItemId: z.string().uuid(),
  movieId: z.string().uuid(),
  movieTitle: z.string().min(1),
  posterPath: z.string().nullable(),
  formats: z.array(z.string()),
  locationLabel: z.string().min(1),
  borrowerName: z.string().min(1),
  /** Batch W3 (#249): the borrower's profile when they are one of the people who use the
   *  app ("I'm borrowing it"); null for anyone else. Defaulted, so a web build that reaches
   *  an API from before W3 still parses its loans. */
  borrowerProfileId: z.string().uuid().nullable().default(null),
  lentDate: z.string().nullable(),
  state: z.enum(['asked_for', 'out', 'back', 'shelved']).optional(),
  neededBy: z.string().nullable().optional(),
  returnedByProfileId: z.string().uuid().nullable().optional(),
  shelvedAt: z.string().datetime({ offset: true }).nullable().optional(),
  isCurrent: z.boolean().optional(),
  section: z.string().nullable().optional(),
  shelf: z.string().nullable().optional(),
  dueDate: z.string().nullable(),
  returnedDate: z.string().nullable(),
  /** Derived server-side from the due date and today, never stored: a stored flag needs a
   *  job to keep it true and is wrong between runs. */
  isOverdue: z.boolean(),
  /** Negative when overdue. Null when no due date was set — "no deadline" is not "due
   *  today", and rendering it as 0 would put every open-ended loan in the red. */
  daysUntilDue: z.number().int().nullable(),
  notes: z.string().nullable(),
})

export const loanListSchema = z.object({
  items: z.array(loanSchema),
  total: z.number().int().nonnegative(),
  openCount: z.number().int().nonnegative(),
  overdueCount: z.number().int().nonnegative(),
})

export type TrashTable = z.infer<typeof trashTableSchema>
export type TrashCount = z.infer<typeof trashCountSchema>
export type TrashRow = z.infer<typeof trashRowSchema>
export type TrashList = z.infer<typeof trashListSchema>
export type PurgePreview = z.infer<typeof purgePreviewSchema>
export type Loan = z.infer<typeof loanSchema>
export type LoanList = z.infer<typeof loanListSchema>

// ---------------------------------------------------------------------------
// Streaming and recommendations (Batch 16) — §7.1, §7.2
// ---------------------------------------------------------------------------

export const offerKindSchema = z.enum(['flatrate', 'rent', 'buy'])

/** Three states since Batch 18 built §3.5's `wanted_list`. Batch 16 shipped two, because
 *  a `wanted` badge that could never appear would have been a legend entry pointing at
 *  nothing — this is the third state arriving with the table behind it. */
export const ownershipStateSchema = z.enum(['owned', 'wanted', 'unowned'])

export const streamingOfferSchema = z.object({
  providerId: z.number().int().positive(),
  providerName: z.string().min(1),
  logoPath: z.string().nullable(),
  kind: offerKindSchema,
})

export const streamingSchema = z.object({
  movieId: z.string().uuid(),
  region: z.string().length(2),
  link: z.string().nullable(),
  offers: z.array(streamingOfferSchema),
  /** True when the film has no TMDB id, so nothing could be looked up — distinct from
   *  "TMDB knows it and has no offers", which is a real answer. */
  unidentified: z.boolean(),
  /** True when TMDB could not be reached. A flag rather than a 5xx, because the client
   *  treats any 5xx as a *network* failure — so a 502 here would blame the reader's
   *  connection for TMDB being down. */
  unavailable: z.boolean(),
})

export const recommendationSchema = z.object({
  tmdbId: z.number().int().positive(),
  title: z.string().min(1),
  year: z.number().int().nullable(),
  overview: z.string(),
  posterPath: z.string().nullable(),
  ownership: ownershipStateSchema,
  movieId: z.string().uuid().nullable(),
})

export const recommendationListSchema = z.object({
  movieId: z.string().uuid(),
  items: z.array(recommendationSchema),
  ownedCount: z.number().int().nonnegative(),
  // Required, not `.default(false)`: the API always sends it (pydantic serialises a
  // defaulted field), and a zod default makes the parsed type optional, which then leaks
  // `boolean | undefined` into every consumer.
  unavailable: z.boolean(),
})

export const newReleaseSchema = z.object({
  tmdbId: z.number().int().positive(),
  title: z.string().min(1),
  releaseDate: z.string().nullable(),
  posterPath: z.string().nullable(),
  overview: z.string(),
  matchedGenres: z.array(z.string()),
  ownership: ownershipStateSchema,
  movieId: z.string().uuid().nullable(),
})

export const newReleaseListSchema = z.object({
  items: z.array(newReleaseSchema),
  basedOnGenres: z.array(z.string()),
})

// ---------------------------------------------------------------------------
// Beyond the shelf, and the film card (Batch T2)
// ---------------------------------------------------------------------------

export const beyondResultSchema = z.object({
  tmdbId: z.number().int().positive(),
  title: z.string().min(1),
  year: z.number().int().nullable(),
  posterPath: z.string().nullable(),
  overview: z.string(),
  /** A film with a page here but no disc — watched, wanted or sold. */
  movieId: z.string().uuid().nullable(),
  lastWatchedAt: z.string().nullable(),
  streamingOn: z.array(z.string()),
  /** Only the first few results are looked up, so an empty `streamingOn` means "none"
   *  only when this is true. */
  streamingChecked: z.boolean(),
  /** An owned film nothing has identified yet whose title reads the same. */
  maybeOwned: z.object({ movieId: z.string().uuid(), title: z.string().min(1) }).nullable(),
})

export const beyondSearchResponseSchema = z.object({
  query: z.string(),
  items: z.array(beyondResultSchema),
  /** TMDB could not be asked — not the same as "asked, and found nothing". */
  unavailable: z.boolean(),
})

export const externalFilmSchema = z.object({
  tmdbId: z.number().int().positive(),
  title: z.string().min(1),
  year: z.number().int().nullable(),
  posterPath: z.string().nullable(),
  backdropPath: z.string().nullable(),
  overview: z.string(),
  runtimeMinutes: z.number().int().positive().nullable(),
  genres: z.array(z.string()),
  cast: z.array(z.string()),
  directors: z.array(z.string()),
  movieId: z.string().uuid().nullable(),
  owned: z.boolean(),
  wanted: z.boolean(),
  region: z.string().length(2),
  link: z.string().nullable(),
  offers: z.array(streamingOfferSchema),
})

export type BeyondResult = z.infer<typeof beyondResultSchema>
export type BeyondSearchResponse = z.infer<typeof beyondSearchResponseSchema>
export type ExternalFilm = z.infer<typeof externalFilmSchema>

export type OfferKind = z.infer<typeof offerKindSchema>
export type OwnershipState = z.infer<typeof ownershipStateSchema>
export type StreamingOffer = z.infer<typeof streamingOfferSchema>
export type Streaming = z.infer<typeof streamingSchema>
export type Recommendation = z.infer<typeof recommendationSchema>
export type RecommendationList = z.infer<typeof recommendationListSchema>
export type NewRelease = z.infer<typeof newReleaseSchema>
export type NewReleaseList = z.infer<typeof newReleaseListSchema>

// ---------------------------------------------------------------------------
// Release calendar and iCal feed (Batch 17) — §3.26, §7.3, §7.4
// ---------------------------------------------------------------------------

export const releaseTypeSchema = z.enum([
  '4k_uhd_release',
  'blu_ray_release',
  'streaming_release',
  'theatrical',
  'award_ceremony',
  'sale_event',
])

export const calendarEntrySchema = z.object({
  id: z.string().uuid(),
  title: z.string().min(1),
  releaseType: releaseTypeSchema,
  typeLabel: z.string().min(1),
  releaseDate: z.string(),
  label: z.string().nullable(),
  region: z.string().length(2),
  url: z.string().nullable(),
  posterPath: z.string().nullable(),
  overview: z.string().nullable(),
  movieId: z.string().uuid().nullable(),
  /** AC7: the film's TMDB id, so a cinema release showing at one of the nine opens its film
   *  page. Defaulted, so an answer cached before AC7 still parses (#205). */
  tmdbId: z.number().int().positive().nullable().default(null),
})

/** Bucketed by day server-side, so the grid is a rendering problem and an empty month is
 *  an explicit empty map rather than something the client infers. */
export const calendarMonthSchema = z.object({
  month: z.string(),
  days: z.record(z.string(), z.array(calendarEntrySchema)),
  total: z.number().int().nonnegative(),
  /** AC7: the release types this month holds, those its `types` filter asked for. A month
   *  from before AC7 held every type, so that is the default. */
  types: z.array(releaseTypeSchema).default(() => [...releaseTypeSchema.options]),
})

export const calendarListSchema = z.object({
  items: z.array(calendarEntrySchema),
  total: z.number().int().nonnegative(),
  /** Batch T5 — when the calendar last refreshed from TMDB. Defaulted, as #205 explains. */
  refreshedAt: z.string().nullable().default(null),
})

/** A path, not a URL: the API cannot know its own public origin without trusting the
 *  `Host` header, so the web app composes the absolute URL from `VITE_API_URL`. */
export const calendarSubscriptionSchema = z.object({
  /** Every type: the feed installed calendars already follow. */
  path: z.string().min(1),
  /** AC7: the same token's feed of one calendar each; null from an API older than AC7. */
  discPath: z.string().min(1).nullable().default(null),
  cinemaPath: z.string().min(1).nullable().default(null),
  createdAt: z.string(),
  replacedPrevious: z.boolean(),
})

export const calendarIngestSchema = z.object({
  created: z.number().int().nonnegative(),
  updated: z.number().int().nonnegative(),
  unchanged: z.number().int().nonnegative(),
  skipped: z.number().int().nonnegative(),
  total: z.number().int().nonnegative(),
  errors: z.array(z.string()),
  dryRun: z.boolean(),
})

export type ReleaseType = z.infer<typeof releaseTypeSchema>
export type CalendarEntry = z.infer<typeof calendarEntrySchema>
export type CalendarMonth = z.infer<typeof calendarMonthSchema>
export type CalendarListing = z.infer<typeof calendarListSchema>
export type CalendarSubscription = z.infer<typeof calendarSubscriptionSchema>
export type CalendarIngest = z.infer<typeof calendarIngestSchema>

// ---------------------------------------------------------------------------
// Wanted list and retailers (Batch 18) — §3.5, §3.16, §5.1, §5.2
// ---------------------------------------------------------------------------

/** A shop's latest price for a want (Batch X11, MK47-05). `price` is a string, as
 *  `maxPrice` is. `title` is what the shop's page called the listing. */
export const shopPriceSchema = z.object({
  retailer: z.string().min(1),
  price: z.string(),
  currency: z.string().length(3),
  title: z.string().nullable(),
  url: z.string(),
  checkedAt: z.string(),
})

export const wantedItemSchema = z.object({
  id: z.string().uuid(),
  movieId: z.string().uuid(),
  movieTitle: z.string().min(1),
  year: z.number().int().nullable(),
  posterPath: z.string().nullable(),
  preferredFormat: z.string().nullable(),
  /** Which edition within that format — "Arte Originale Slipcover", "Steelbook". Free
   *  text, because boutique edition names are invented per release. */
  preferredEdition: z.string().nullable(),
  /** A string, not a number: money must not round-trip through a float, and this is the
   *  threshold Batch 20's price alerts compare against. */
  maxPrice: z.string().nullable(),
  currency: z.string().length(3),
  /** "Still looking" — a decision. Distinct from `deleted_at`, which is an accident. */
  isActive: z.boolean(),
  notes: z.string().nullable(),
  /** Wanting a film you own is not an error — a DVD-to-4K upgrade is exactly that. */
  ownedAlready: z.boolean(),
  addedAt: z.string(),
  /** AH1 (#397): who added the want, for the page to say whose it is. Either person adds,
   *  changes and removes any want (#398), so it is not a permission. Null for a want with no
   *  adder, and defaulted, so the page parses an API without it yet. */
  addedById: z.string().uuid().nullable().default(null),
  addedByName: z.string().nullable().default(null),
  /** Batch V9: one review per site, of the want's format where found. Defaulted, so the
   *  page parses an API without it yet. */
  reviews: z.array(filmReviewSchema).default([]),
  /** Batch X11: each shop's latest price, cheapest first. Defaulted, so the page parses an
   *  API without it yet. */
  shopPrices: z.array(shopPriceSchema).default([]),
})

export const wantedListSchema = z.object({
  items: z.array(wantedItemSchema),
  total: z.number().int().nonnegative(),
  activeCount: z.number().int().nonnegative(),
})

export const scraperTypeSchema = z.enum(['built_in', 'generic_css', 'custom'])
export const scrapeFrequencySchema = z.enum(['daily', 'weekly', 'manual'])

export const retailerSchema = z.object({
  id: z.string().uuid(),
  name: z.string().min(1),
  baseUrl: z.string().min(1),
  dealsUrl: z.string().nullable(),
  searchUrlTemplate: z.string().nullable(),
  scraperType: scraperTypeSchema,
  scraperConfig: z.record(z.string(), z.unknown()),
  scrapeFrequency: scrapeFrequencySchema,
  enabled: z.boolean(),
  currency: z.string().length(3),
  region: z.string().length(2),
  notes: z.string().nullable(),
  lastScrapedAt: z.string().nullable(),
  lastScrapeStatus: z.string().nullable(),
  lastScrapeError: z.string().nullable(),
  consecutiveFailures: z.number().int().nonnegative(),
  /** Batch X11: scheduled checks in a row this shop refused half its requests or more; at
   *  seven it is asked weekly. Defaulted for an API without it yet. */
  refusedNights: z.number().int().nonnegative().default(0),
  askedWeekly: z.boolean().default(false),
  /** False until Batch 19 gives this retailer selectors — so the page can say "not
   *  configured" rather than implying a working scraper exists. */
  isConfigured: z.boolean(),
  addedAt: z.string(),
})

export const retailerListSchema = z.object({
  items: z.array(retailerSchema),
  total: z.number().int().nonnegative(),
  enabledCount: z.number().int().nonnegative(),
  configuredCount: z.number().int().nonnegative(),
})

export const retailerSeedSchema = z.object({
  created: z.number().int().nonnegative(),
  existing: z.number().int().nonnegative(),
  names: z.array(z.string()),
})

export type ShopPrice = z.infer<typeof shopPriceSchema>
export type WantedItem = z.infer<typeof wantedItemSchema>
export type WantedList = z.infer<typeof wantedListSchema>
export type ScraperType = z.infer<typeof scraperTypeSchema>
export type ScrapeFrequency = z.infer<typeof scrapeFrequencySchema>
export type RetailerRow = z.infer<typeof retailerSchema>
export type RetailerList = z.infer<typeof retailerListSchema>
export type RetailerSeed = z.infer<typeof retailerSeedSchema>

// ---------------------------------------------------------------------------
// Scraper framework (Batch 19) — §5.3, §5.4
// ---------------------------------------------------------------------------

/** What §5.4's "test scraper" found, and whether it looks like a price.
 *
 *  `ok` is **not** "the request succeeded" — a page that fetched perfectly and yielded a
 *  plausible wrong number reports `ok: false` with reasons. That distinction is the whole
 *  reason the tool exists before a retailer is enabled. */
export const scraperTestSchema = z.object({
  fetched: z.boolean(),
  finalUrl: z.string().nullable(),
  title: z.string().nullable(),
  rawPriceText: z.string().nullable(),
  price: z.string().nullable(),
  currency: z.string().nullable(),
  listingUrl: z.string().nullable(),
  ok: z.boolean(),
  reasons: z.array(z.string()),
  error: z.string().nullable(),
})

export const builtInScraperSchema = z.object({
  name: z.string().min(1),
  searchUrlTemplate: z.string().min(1),
  scraperConfig: z.record(z.string(), z.unknown()),
  /** True only after a permitted live check. A selector nobody has run is a guess. */
  verified: z.boolean(),
  note: z.string().nullable(),
})

export const builtInScraperListSchema = z.object({
  items: z.array(builtInScraperSchema),
  unverified: z.array(z.string()),
})

export const scrapeOutcomeSchema = z.object({
  retailer: z.string().min(1),
  wantedTitle: z.string().min(1),
  ok: z.boolean(),
  price: z.string().nullable(),
  /** The currency `price` was read in. Never converted (`DECISIONS.md` #79), so a report
   *  showing the number must show this beside it rather than assuming pounds. */
  currency: z.string().nullable(),
  /** The format actually priced, set only when it is not the one wanted. A fallback is
   *  allowed but never silent: a `maxPrice` alert compares against whatever was priced. */
  substitutedFormat: z.string().nullable(),
  /** False only when the wanted edition was not on the shelf and a different one was
   *  priced; null when the want named no edition. */
  editionMatched: z.boolean().nullable(),
  /** Nothing was attempted — these shops sell discs and the want is for a digital copy.
   *  Neither a success nor a failure, and not counted towards auto-disable. */
  skipped: z.boolean(),
  /** The shop was asked, answered with real listings, and has not got this film. Also
   *  neither a success nor a failure — a boutique label that does not carry a blockbuster
   *  has not broken, and must not be switched off for saying so. */
  notStocked: z.boolean(),
  url: z.string().nullable(),
  reasons: z.array(z.string()),
  error: z.string().nullable(),
})

export const scrapeRunSchema = z.object({
  outcomes: z.array(scrapeOutcomeSchema),
  succeeded: z.number().int().nonnegative(),
  failed: z.number().int().nonnegative(),
  skipped: z.number().int().nonnegative(),
  notStocked: z.number().int().nonnegative(),
  /** Wants whose shop answered with an empty results page — neither a failure nor a
   *  claim the shop has not got it (`DECISIONS.md` #125).
   *
   *  **Optional, not defaulted.** `.default()` leaves the *input* type optional, which
   *  the response parser then cannot assign; and optional is the honest shape anyway —
   *  an API deployed a minute before the web app does not send this field, and a run row
   *  that fails to parse is a worse outcome than one missing a count. Read it as
   *  `?? 0`. */
  noResults: z.number().int().nonnegative().optional(),
  written: z.number().int().nonnegative(),
  disabled: z.array(z.string()),
  dryRun: z.boolean(),
})

export type ScraperTest = z.infer<typeof scraperTestSchema>
export type BuiltInScraper = z.infer<typeof builtInScraperSchema>
export type BuiltInScraperList = z.infer<typeof builtInScraperListSchema>
export type ScrapeOutcome = z.infer<typeof scrapeOutcomeSchema>
export type ScrapeRun = z.infer<typeof scrapeRunSchema>

// ---------------------------------------------------------------------------
// Notifications and push (Batch 11) — §6.1, §6.2, §5.11
// ---------------------------------------------------------------------------

/** The application server's public key, for `pushManager.subscribe`.
 *
 *  `configured: false` is a first-class answer, not an error. It is the state the app was
 *  in for TMDB for an unknown length of time behind a fully green gate — a feature simply
 *  absent from the deployment, with the front end unable to say so. Here the UI can. */
export const vapidKeySchema = z.object({
  publicKey: z.string().nullable(),
  configured: z.boolean(),
})

/** One registered device.
 *
 *  There is no `endpoint` field and there must never be one: the endpoint is a bearer
 *  capability — anyone holding it can push to that device — and the UI only needs enough
 *  to tell two rows apart. */
export const pushSubscriptionSchema = z.object({
  id: z.string().uuid(),
  deviceLabel: z.string().nullable(),
  endpointPreview: z.string().min(1),
  pushService: z.string().min(1),
  userAgent: z.string().nullable(),
  createdAt: z.string(),
  lastUsedAt: z.string().nullable(),
  failureCount: z.number().int().nonnegative(),
})

export const pushSubscriptionListSchema = z.object({
  items: z.array(pushSubscriptionSchema),
  total: z.number().int().nonnegative(),
  /** Batch X3: when the push service last refused one of this person's devices, while none
   *  is live; null otherwise. Defaulted so the page parses an API a deploy behind. */
  stoppedAt: z.string().nullable().default(null),
})

/** Batch X3: what the server holds for this browser's subscription. */
export const pushDeviceStatusSchema = z.object({
  state: z.enum(['live', 'refused', 'removed', 'unknown']),
  revokedAt: z.string().nullable(),
})

export const notificationPreferenceSchema = z.object({
  dealsEnabled: z.boolean(),
  saleEventsEnabled: z.boolean(),
  releasesEnabled: z.boolean(),
  loansEnabled: z.boolean(),
  movieNightEnabled: z.boolean(),
  collectionAdditionsEnabled: z.boolean().optional(),
  cinemasEnabled: z.boolean().optional(),
  cinemasOlderOnly: z.boolean().optional(),
  /** AG6 (#383): only Wanted-list deals, at once; no upgrades and no daily summary.
   *  Optional so the page parses an API a deploy behind. */
  dealsWantedOnly: z.boolean().optional(),
  digestMode: z.boolean(),
  digestHourLocal: z.number().int().min(0).max(23),
  quietHoursStart: z.string().nullable(),
  quietHoursEnd: z.string().nullable(),
  quietHoursTimezone: z.string().min(1),
  /** AJ2 (#411): the categories this person can be sent, so their settings show only those
   *  switches. Optional, so a page newer than the API still reads its answer. */
  receives: z.array(z.string()).optional(),
})

export const notificationSchema = z.object({
  id: z.string().uuid(),
  category: z.string().min(1),
  status: z.enum(['queued', 'sent', 'suppressed', 'failed']),
  title: z.string().min(1),
  body: z.string(),
  url: z.string().nullable(),
  createdAt: z.string(),
  deliverAfter: z.string().nullable(),
  deferredReason: z.string().nullable(),
  suppressedReason: z.string().nullable(),
  sentAt: z.string().nullable(),
  deliveredCount: z.number().int().nonnegative(),
})

export const notificationListSchema = z.object({
  items: z.array(notificationSchema),
  total: z.number().int().nonnegative(),
  queuedCount: z.number().int().nonnegative(),
})

/** What the test button did.
 *
 *  `delivered` separates "I pressed test and nothing happened" into three different
 *  problems: no devices, the push service refused, or it was delivered and the browser
 *  chose not to show it. */
export const testNotificationSchema = z.object({
  notificationId: z.string().uuid(),
  delivered: z.number().int().nonnegative(),
  devicesTried: z.number().int().nonnegative(),
  subscriptionsRemoved: z.number().int().nonnegative(),
  status: z.enum(['queued', 'sent', 'suppressed', 'failed']),
  suppressedReason: z.string().nullable(),
})

export const reminderRunSchema = z.object({
  asOf: z.string(),
  seasonsSeeded: z.number().int().nonnegative(),
  saleEvents: z.number().int().nonnegative(),
  releases: z.number().int().nonnegative(),
  overdueLoans: z.number().int().nonnegative(),
  /** AC5 (#345): cinema trips whose showing is today, reminded on its morning. Defaulted for an
   *  API from before AC5. */
  cinemaTrips: z.number().int().nonnegative().default(0),
  queued: z.number().int().nonnegative(),
  delivered: z.number().int().nonnegative(),
})

export type VapidKey = z.infer<typeof vapidKeySchema>
export type PushSubscriptionRecord = z.infer<typeof pushSubscriptionSchema>
export type PushSubscriptionList = z.infer<typeof pushSubscriptionListSchema>
export type PushDeviceStatus = z.infer<typeof pushDeviceStatusSchema>
export type NotificationPreference = z.infer<typeof notificationPreferenceSchema>
export type NotificationRecord = z.infer<typeof notificationSchema>
export type NotificationList = z.infer<typeof notificationListSchema>
export type TestNotificationResult = z.infer<typeof testNotificationSchema>
export type ReminderRun = z.infer<typeof reminderRunSchema>

// ---------------------------------------------------------------------------
// Daily scraping, drop alerts and the roll-up (Batch 20) — §5.5, §5.6, §5.8
// ---------------------------------------------------------------------------

/** One recorded scrape run.
 *
 *  `attempted` minus `notStocked` is the denominator `DECISIONS.md` #112's corrected §5.5
 *  criterion compares `written` against. A shop that answered honestly and has not got the
 *  film is neither a gap nor a failure (#107), which is why it has its own count. */
export const scrapeRunRecordSchema = z.object({
  id: z.string().uuid(),
  startedAt: z.string(),
  finishedAt: z.string().nullable(),
  trigger: z.enum(['cron', 'manual']),
  dryRun: z.boolean(),
  attempted: z.number().int().nonnegative(),
  notStocked: z.number().int().nonnegative(),
  noResults: z.number().int().nonnegative().optional(),
  skipped: z.number().int().nonnegative(),
  succeeded: z.number().int().nonnegative(),
  failed: z.number().int().nonnegative(),
  written: z.number().int().nonnegative(),
  alertsQueued: z.number().int().nonnegative(),
  failures: z.array(z.record(z.string(), z.string())),
  disabledRetailers: z.array(z.string()),
  error: z.string().nullable(),
})

export const scrapeRunListSchema = z.object({
  items: z.array(scrapeRunRecordSchema),
  total: z.number().int().nonnegative(),
})

export const aggregationSchema = z.object({
  daysAggregated: z.number().int().nonnegative(),
  rowsWritten: z.number().int().nonnegative(),
  rowsMerged: z.number().int().nonnegative(),
  rawRowsRemoved: z.number().int().nonnegative(),
})

export const dailyRunSchema = z.object({
  runId: z.string().uuid(),
  written: z.number().int().nonnegative(),
  attempted: z.number().int().nonnegative(),
  notStocked: z.number().int().nonnegative(),
  noResults: z.number().int().nonnegative().optional(),
  skipped: z.number().int().nonnegative(),
  succeeded: z.number().int().nonnegative(),
  failed: z.number().int().nonnegative(),
  alertsQueued: z.number().int().nonnegative(),
  pushesSent: z.number().int().nonnegative(),
  disabledRetailers: z.array(z.string()),
  failures: z.array(z.record(z.string(), z.string())),
  aggregation: aggregationSchema.nullable(),
  dryRun: z.boolean(),
})

export type ScrapeRunRecord = z.infer<typeof scrapeRunRecordSchema>
export type ScrapeRunList = z.infer<typeof scrapeRunListSchema>
export type Aggregation = z.infer<typeof aggregationSchema>
export type DailyRun = z.infer<typeof dailyRunSchema>

// ---------------------------------------------------------------------------
// AI assistant — client and caps (Batch 30) — §9.1, §9.7
// ---------------------------------------------------------------------------

/** Whether the assistant works in **this** deployment.
 *
 *  `configured: false` is a first-class answer. `ANTHROPIC_API_KEY` lives only in a Railway
 *  variable, and the TMDB outage is what a missing one looks like when nothing in the code
 *  can observe its absence. */
export const aiStatusSchema = z.object({
  configured: z.boolean(),
  model: z.string().min(1),
})

/** An answer, with what producing it cost.
 *
 *  `costUsd` is a **string** because it is a decimal: a short question costs a fraction of
 *  a penny and a float would not round to what was billed. */
export const aiAnswerSchema = z.object({
  id: z.string().uuid(),
  text: z.string(),
  model: z.string().min(1),
  inputTokens: z.number().int().nonnegative(),
  outputTokens: z.number().int().nonnegative(),
  cacheReadTokens: z.number().int().nonnegative(),
  cacheWriteTokens: z.number().int().nonnegative(),
  costUsd: z.string(),
  stopReason: z.string().nullable(),
  latencyMs: z.number().int().nonnegative(),
  error: z.string().nullable(),
})

export const aiUsageSchema = z.object({
  messages: z.number().int().nonnegative(),
  messageCap: z.number().int().nonnegative(),
  messagesRemaining: z.number().int().nonnegative(),
  costUsd: z.string(),
  costCapUsd: z.string(),
  blocked: z.boolean(),
  limitMessage: z.string().nullable(),
  resetsAt: z.string(),
})

export const aiSettingsSchema = z.object({
  dailyMessageCap: z.number().int().nonnegative(),
  dailyCostCapUsd: z.string(),
})

export type AiStatus = z.infer<typeof aiStatusSchema>
export type AiAnswer = z.infer<typeof aiAnswerSchema>
export type AiUsage = z.infer<typeof aiUsageSchema>
export type AiSettings = z.infer<typeof aiSettingsSchema>

// ---------------------------------------------------------------------------
// AI conversations, tools and confirmation (Batch 31) — §9.2, §9.3, §9.4
// ---------------------------------------------------------------------------

export const aiToolSummarySchema = z.object({
  name: z.string().min(1),
  description: z.string(),
  /** Whether using it changes something — and therefore whether it will ask first. */
  writes: z.boolean(),
})

export const aiToolListSchema = z.object({
  role: z.string().min(1),
  items: z.array(aiToolSummarySchema),
  total: z.number().int().nonnegative(),
})

export const aiConversationSchema = z.object({
  id: z.string().uuid(),
  title: z.string(),
  createdAt: z.string(),
  updatedAt: z.string(),
})

export const aiConversationListSchema = z.object({
  items: z.array(aiConversationSchema),
  total: z.number().int().nonnegative(),
})

export const aiChatMessageSchema = z.object({
  id: z.string().uuid(),
  role: z.string().min(1),
  text: z.string(),
  sequence: z.number().int().positive(),
  createdAt: z.string(),
})

/** A write Claude asked for and has **not** performed.
 *
 *  `input` is carried in full because §9.4's prompt has to say what will actually happen —
 *  "Claude wants to use a tool" is not a decision anyone can make. */
export const aiPendingToolCallSchema = z.object({
  id: z.string().uuid(),
  toolName: z.string().min(1),
  input: z.record(z.string(), z.unknown()),
})

export const aiConversationDetailSchema = aiConversationSchema.extend({
  messages: z.array(aiChatMessageSchema),
  pendingToolCalls: z.array(aiPendingToolCallSchema),
})

export type AiToolSummary = z.infer<typeof aiToolSummarySchema>
export type AiToolList = z.infer<typeof aiToolListSchema>
export type AiConversation = z.infer<typeof aiConversationSchema>
export type AiConversationList = z.infer<typeof aiConversationListSchema>
export type AiChatMessage = z.infer<typeof aiChatMessageSchema>
export type AiPendingToolCall = z.infer<typeof aiPendingToolCallSchema>
export type AiConversationDetail = z.infer<typeof aiConversationDetailSchema>

// ---------------------------------------------------------------------------
// Item photos (Batch 25) — §3.10
// ---------------------------------------------------------------------------

/** One photo's metadata.
 *
 *  There is no `data` field and there must never be one: a five-photo gallery as base64
 *  would be about a megabyte of JSON re-sent on every render. The browser fetches `url`,
 *  which is a cacheable image with a strong `ETag`. */
export const itemPhotoSchema = z.object({
  id: z.string().uuid(),
  url: z.string().min(1),
  caption: z.string().nullable(),
  width: z.number().int().positive(),
  height: z.number().int().positive(),
  byteSize: z.number().int().positive(),
  position: z.number().int().nonnegative(),
  createdAt: z.string(),
})

export const itemPhotoListSchema = z.object({
  items: z.array(itemPhotoSchema),
  total: z.number().int().nonnegative(),
  /** How many more §3.10's five-per-item ceiling allows. */
  remaining: z.number().int().nonnegative(),
})

export type ItemPhoto = z.infer<typeof itemPhotoSchema>
export type ItemPhotoList = z.infer<typeof itemPhotoListSchema>

// ---------------------------------------------------------------------------
// eBay (Batch 28) — §4.1, §4.3
// ---------------------------------------------------------------------------

/** One comparable group of *current listings* on eBay UK.
 *
 *  **`sampleSize` must be shown wherever `median` is shown.** `DECISIONS.md` #129 measured
 *  a naive keyword-search median at £30.45 against a real plain-Blu-ray median of £12.21 —
 *  149% high, and entirely plausible on a card. A price with no sample size behind it is
 *  the same failure waiting to happen. */
export const ebayPriceSegmentSchema = z.object({
  formatCode: z.string().min(1),
  edition: z.enum(['standard', 'collector']),
  /** eBay's **numeric** condition code — the only stable key. `condition` is a localised
   *  display string: #129 found 16 distinct values for about five real conditions, in
   *  three languages, in one result set. `'unknown'` is its own bucket, never a default. */
  conditionId: z.string().min(1),
  conditionLabel: z.string().min(1),
  sampleSize: z.number().int().nonnegative(),
  /** A string, not a number: a price is money and must not round-trip through a float. */
  median: z.string(),
  low: z.string(),
  high: z.string(),
  currency: z.string().min(1),
})

/** A disc's value as a used copy, from one live search — Batch X6 (`DECISIONS.md` #256).
 *  `sampleSize`, `low` and `high` describe the listings it rests on, before any `factor`. */
export const ebayUsedValueSchema = z.object({
  price: z.string().min(1),
  currency: z.string().min(1),
  basis: valueBasisSchema,
  sampleSize: z.number().int().positive(),
  low: z.string().min(1),
  high: z.string().min(1),
  factor: z.string().nullable(),
  valuedAs: z.string().min(1),
})

/** What a title is currently being **asked** for — never what it sold for.
 *
 *  Sold comps are unobtainable: Marketplace Insights is closed to new applicants and eBay
 *  put sold listings behind a login wall in late August 2026 (`DECISIONS.md` #16, #126).
 *  `basis` carries the exact words every surface must display. */
export const ebayPriceEstimateSchema = z.object({
  filmTitle: z.string().min(1),
  formatCode: z.string().nullable(),
  marketplaceId: z.string().min(1),
  considered: z.number().int().nonnegative(),
  matched: z.number().int().nonnegative(),
  segments: z.array(ebayPriceSegmentSchema),
  headline: ebayPriceSegmentSchema.nullable(),
  /** Why the rest were rejected, by reason and count. **Part of the answer, not
   *  diagnostics**: a search matching 4 of 200 is either a rare disc or a broken filter,
   *  and this is what tells the two apart. */
  rejected: z.record(z.string(), z.number().int().nonnegative()),
  unusable: z.number().int().nonnegative(),
  basis: z.string().min(1),
  /** Batch X6: the disc's value as a used copy. Null when too few used and New listings
   *  matched. */
  usedValue: ebayUsedValueSchema.nullable().default(null),
})

/** A link that opens eBay's "start your listing" form with the title filled in.
 *
 *  Nothing is created by asking for it. Phase 4.3's Option A — a Sell API draft listing —
 *  describes something eBay does not do, so the app holds no selling credential and never
 *  creates a live listing (`DECISIONS.md` #142). */
export const ebayListingUrlSchema = z.object({
  url: z.string().min(1),
  suggestedTitle: z.string().min(1),
  /** The disc's value as a used copy (Batch X6), unshaded. Null when too few matched. */
  suggestedPrice: z.string().nullable(),
})

export type EbayPriceSegment = z.infer<typeof ebayPriceSegmentSchema>
export type EbayUsedValue = z.infer<typeof ebayUsedValueSchema>
export type ValueBasis = z.infer<typeof valueBasisSchema>
export type EbayPriceEstimate = z.infer<typeof ebayPriceEstimateSchema>
export type EbayListingUrl = z.infer<typeof ebayListingUrlSchema>

// ---------------------------------------------------------------------------
// The collection's value (Batch T6)
// ---------------------------------------------------------------------------

export const valuationRunSchema = z.object({
  id: z.string().uuid(),
  trigger: z.enum(['job', 'admin']),
  status: z.enum(['running', 'finished', 'budget_spent', 'stopped', 'abandoned']),
  startedAt: z.string(),
  finishedAt: z.string().nullable(),
  budget: z.number().int().nonnegative(),
  calls: z.number().int().nonnegative(),
  priced: z.number().int().nonnegative(),
  notPriced: z.number().int().nonnegative(),
  failed: z.number().int().nonnegative(),
  remaining: z.number().int().nonnegative().nullable(),
  lastError: z.string().nullable(),
})

export const usedSalesRunSchema = z.object({
  status: z.enum(['running', 'finished', 'budget_spent', 'stopped', 'abandoned']),
  trigger: z.enum(['admin', 'job']),
  startedAt: z.string(),
  finishedAt: z.string().nullable(),
  budget: z.number().int().nonnegative(),
  calls: z.number().int().nonnegative(),
  searched: z.number().int().nonnegative(),
  checked: z.number().int().nonnegative(),
  sold: z.number().int().nonnegative(),
  ended: z.number().int().nonnegative(),
  lastError: z.string().nullable(),
})

export const usedSalesStartSchema = z.object({
  outcome: z.enum(['started', 'inactive', 'running', 'budget_spent']),
  run: usedSalesRunSchema.nullable(),
})

/** What the owned discs add up to as used copies at current eBay **asking** prices — never
 *  what they would sell for (`DECISIONS.md` #16, #126, #256). `basis` and `valuedAs` carry
 *  the words to show. */
export const collectionValueSchema = z.object({
  total: z.string().nullable(),
  currency: z.string().min(1),
  basis: z.string().min(1),
  /** Batch X6. Defaulted, as #205 explains: a total cached before X6 was new copies'. */
  valuedAs: z.string().min(1).nullable().default(null),
  discs: z.number().int().nonnegative(),
  pricedDiscs: z.number().int().nonnegative(),
  /** AA10a: physical discs whose current figure rests on at least three observed sales. */
  salesBackedDiscs: z.number().int().nonnegative().default(0),
  notPricedDiscs: z.number().int().nonnegative(),
  uncheckedDiscs: z.number().int().nonnegative(),
  checkedFrom: z.string().nullable(),
  checkedTo: z.string().nullable(),
  due: z.number().int().nonnegative(),
  budgetLeft: z.number().int().nonnegative(),
  dailyShare: z.number().int().positive(),
  minSample: z.number().int().positive(),
  run: valuationRunSchema.nullable(),
  salesRun: usedSalesRunSchema.nullable().default(null),
  salesBudgetLeft: z.number().int().nonnegative().default(0),
})

export const valuationStartSchema = z.object({
  outcome: z.enum(['started', 'running', 'budget_spent', 'nothing_due']),
  run: valuationRunSchema.nullable(),
  due: z.number().int().nonnegative(),
  budgetLeft: z.number().int().nonnegative(),
})

// ---------------------------------------------------------------------------
// The bid trial (Batch V6, #228: "trial first")
// ---------------------------------------------------------------------------

/** One film and format in the trial's sample, and what its one search found. Null
 *  `results`, `asking` and `bids` mean eBay did not answer for it, and `error` says why. */
export const trialFilmSchema = z.object({
  movieId: z.string().uuid(),
  title: z.string().min(1),
  formatCode: z.string().min(1),
  copies: z.number().int().positive(),
  stored: z.object({ price: z.string().min(1), sampleSize: z.number().int().nonnegative() }),
  results: z
    .object({
      total: z.number().int().nonnegative().nullable(),
      returned: z.number().int().nonnegative(),
      buyItNow: z.number().int().nonnegative(),
      auctionOnly: z.number().int().nonnegative(),
    })
    .nullable(),
  asking: z.object({ price: z.string().nullable(), sampleSize: z.number().int().nonnegative() }).nullable(),
  bids: z
    .object({
      counted: z.number().int().nonnegative(),
      withoutBids: z.number().int().nonnegative(),
      rejected: z.number().int().nonnegative(),
      price: z.string().nullable(),
      endingSoon: z.number().int().nonnegative(),
    })
    .nullable(),
  error: z.string().nullable().default(null),
})

const trialTotalSchema = z.object({
  total: z.string().min(1),
  discs: z.number().int().nonnegative(),
})

/** The trial's answer for one format, or for all of them (`formatCode` null). */
export const trialSummarySchema = z.object({
  formatCode: z.string().nullable(),
  films: z.number().int().nonnegative(),
  withBids: z.number().int().nonnegative(),
  withBidsEndingSoon: z.number().int().nonnegative(),
  auctionsCounted: z.number().int().nonnegative(),
  endingSoon: z.number().int().nonnegative(),
  compared: z.number().int().nonnegative(),
  bidToAskingPercent: z.number().int().nonnegative().nullable(),
  cut: z.number().int().nonnegative(),
  auctionOnlyPlaces: z.number().int().nonnegative(),
  askingSample: z.number().int().nonnegative(),
  storedSample: z.number().int().nonnegative(),
  askingLost: z.number().int().nonnegative(),
  stored: trialTotalSchema,
  asking: trialTotalSchema,
  bids: trialTotalSchema,
  blend: trialTotalSchema.extend({
    fromBids: z.number().int().nonnegative(),
    fromAsking: z.number().int().nonnegative(),
  }),
})

export const bidTrialReportSchema = z.object({
  sampled: z.number().int().nonnegative(),
  films: z.array(trialFilmSchema),
  formats: z.array(trialSummarySchema),
  overall: trialSummarySchema,
})

/** The latest bid trial: its run and its report so far. It saves no prices. */
export const bidTrialSchema = z.object({
  id: z.string().uuid(),
  status: z.enum(['running', 'finished', 'budget_spent', 'stopped', 'abandoned']),
  startedAt: z.string(),
  finishedAt: z.string().nullable(),
  budget: z.number().int().nonnegative(),
  calls: z.number().int().nonnegative(),
  failed: z.number().int().nonnegative(),
  lastError: z.string().nullable(),
  sampleSize: z.number().int().positive(),
  minSample: z.number().int().positive(),
  endingWindowHours: z.number().int().positive(),
  dailyShare: z.number().int().positive(),
  currency: z.string().min(1),
  report: bidTrialReportSchema.nullable(),
})

export const bidTrialStartSchema = z.object({
  outcome: z.enum(['started', 'running', 'budget_spent', 'nothing_to_sample']),
  trial: bidTrialSchema.nullable(),
  sampled: z.number().int().nonnegative(),
  budgetLeft: z.number().int().nonnegative(),
})

// ---------------------------------------------------------------------------
// The Blu-ray.com backfill (Batch T7) — DECISIONS.md #202, within #110
// ---------------------------------------------------------------------------

export const specCoverageSchema = z.object({
  discs: z.number().int().nonnegative(),
  withSpecs: z.number().int().nonnegative(),
  accepted: z.number().int().nonnegative(),
  needsYou: z.number().int().nonnegative(),
  noMatch: z.number().int().nonnegative(),
  skipped: z.number().int().nonnegative(),
  notSearched: z.number().int().nonnegative(),
})

export const specRunSchema = z.object({
  id: z.string().uuid(),
  trigger: z.enum(['job', 'admin']),
  status: z.enum(['running', 'finished', 'budget_spent', 'stopped', 'halted', 'abandoned']),
  startedAt: z.string(),
  finishedAt: z.string().nullable(),
  searchBudget: z.number().int().nonnegative(),
  searches: z.number().int().nonnegative(),
  searched: z.number().int().nonnegative(),
  accepted: z.number().int().nonnegative(),
  queued: z.number().int().nonnegative(),
  noMatch: z.number().int().nonnegative(),
  restored: z.number().int().nonnegative(),
  fetchBudget: z.number().int().nonnegative(),
  fetched: z.number().int().nonnegative(),
  applied: z.number().int().nonnegative(),
  sentBack: z.number().int().nonnegative(),
  fetchFailed: z.number().int().nonnegative(),
  lastError: z.string().nullable(),
})

export const specBackfillSchema = z.object({
  searchConfigured: z.boolean(),
  halted: z.boolean(),
  haltedReason: z.string().nullable(),
  coverage: specCoverageSchema,
  run: specRunSchema.nullable(),
  searchesThisMonth: z.number().int().nonnegative(),
  monthlyCeiling: z.number().int().nonnegative(),
  searchesPerRun: z.number().int().nonnegative(),
  fetchesPerRun: z.number().int().nonnegative(),
})

/**
 * One Blu-ray.com page the search proposed. `matches`: same film, format, UK edition.
 * AI2 (#406): `edition` is the special edition's own words (null for the standard release),
 * with its label, release date (YYYY-MM-DD) and format beside it, and whether it is a
 * SteelBook or other packaging.
 */
export const specCandidateSchema = z.object({
  url: z.string().min(1),
  title: z.string().min(1),
  country: z.string().nullable(),
  edition: z.string().nullable(),
  matches: z.boolean(),
  origin: z.enum(['search', 'restored']),
  standard: z.boolean(),
  label: z.string().nullable(),
  released: z.string().nullable(),
  formatLabel: z.string().nullable(),
  packaging: z.boolean(),
})

export const specQueueItemSchema = z.object({
  lookupId: z.string().uuid(),
  collectionItemId: z.string().uuid(),
  movieId: z.string().uuid(),
  filmTitle: z.string().min(1),
  year: z.number().int().nullable(),
  formatCode: z.string().min(1),
  location: z.string().nullable(),
  status: z.enum(['needs_you', 'no_match']),
  note: z.string().nullable(),
  searchQuery: z.string().nullable(),
  candidates: z.array(specCandidateSchema),
  /** Where the copy is kept: a query value ("Front|1st") and its heading (AI2). */
  place: z.string(),
  placeLabel: z.string().min(1),
  /** The page its shelf's tap would take: its one release that is not packaging. */
  standardUrl: z.string().nullable(),
})

export const specShelfSchema = z.object({
  place: z.string(),
  label: z.string().min(1),
  discs: z.number().int().positive(),
})

/** One shelf's waiting discs, and every shelf with a disc waiting, in the collection's order. */
export const specQueueSchema = z.object({
  items: z.array(specQueueItemSchema),
  total: z.number().int().nonnegative(),
  shelves: z.array(specShelfSchema),
  place: z.string().nullable(),
})

/** A shelf's tap: the discs it settled, and any it left with the reason. */
export const specStandardResultSchema = z.object({
  accepted: z.array(z.string().uuid()),
  left: z.array(z.object({ lookupId: z.string().uuid(), reason: z.string() })),
})

/** Discs marked as having no UK page, shelf by shelf, so one can be put back (AI2). */
export const specSkippedSchema = z.object({
  items: z.array(
    z.object({
      lookupId: z.string().uuid(),
      movieId: z.string().uuid(),
      filmTitle: z.string().min(1),
      year: z.number().int().nullable(),
      formatCode: z.string().min(1),
      place: z.string(),
      placeLabel: z.string().min(1),
      note: z.string().nullable(),
      decidedAt: z.string().nullable(),
    }),
  ),
  total: z.number().int().nonnegative(),
})

export const specDecisionSchema = z.object({
  lookupId: z.string().uuid(),
  status: z.enum(['needs_you', 'no_match', 'accepted', 'done', 'skipped']),
  acceptedUrl: z.string().nullable(),
  how: z.enum(['auto', 'confirmed', 'pasted', 'restored']).nullable(),
})

export const specBatchStartSchema = z.object({
  outcome: z.enum(['started', 'running', 'halted', 'nothing_due']),
  run: specRunSchema.nullable(),
})

// ---------------------------------------------------------------------------
// Identifying the unmatched films (Batch T9)
// ---------------------------------------------------------------------------

export const identifyRunSchema = z.object({
  id: z.string().uuid(),
  status: z.enum(['running', 'finished', 'stopped', 'abandoned']),
  startedAt: z.string(),
  finishedAt: z.string().nullable(),
  films: z.number().int().nonnegative(),
  identified: z.number().int().nonnegative(),
  queued: z.number().int().nonnegative(),
  setAside: z.number().int().nonnegative(),
  unchanged: z.number().int().nonnegative(),
  failed: z.number().int().nonnegative(),
  searches: z.number().int().nonnegative(),
  lastError: z.string().nullable(),
})

export const identifyOverviewSchema = z.object({
  unidentified: z.number().int().nonnegative(),
  waiting: z.number().int().nonnegative(),
  setAsideTv: z.number().int().nonnegative(),
  setAsideNotFilm: z.number().int().nonnegative(),
  skipped: z.number().int().nonnegative(),
  identified: z.number().int().nonnegative(),
  /** Batch X9: identified films with an open doubt. Optional, so the page reads an API
   *  without it yet. */
  inDoubt: z.number().int().nonnegative().optional(),
  run: identifyRunSchema.nullable(),
})

/** The film a choice would merge into, shown beside the one waiting. */
export const filmInCollectionSchema = z.object({
  movieId: z.string().uuid(),
  title: z.string(),
  year: z.number().int().nullable(),
  discs: z.number().int().nonnegative(),
  watches: z.number().int().nonnegative(),
})

export const identifyCandidateSchema = z.object({
  tmdbId: z.number().int().positive(),
  title: z.string(),
  year: z.number().int().nullable(),
  posterPath: z.string().nullable(),
  overview: z.string(),
  votes: z.number().int().nonnegative(),
  notes: z.array(z.string()),
  /** Set when the collection already has this film: choosing it merges the two. */
  inCollection: filmInCollectionSchema.nullable(),
  /** Batch Y5: `tv` for a series, whose `tmdbId` is the series' own. Optional, as #205
   *  explains, so an answer from before it parses as it did; absent is a film. */
  mediaType: z.enum(['film', 'tv']).optional(),
})

export const identifyQueueItemSchema = z.object({
  movieId: z.string().uuid(),
  title: z.string(),
  discs: z.array(z.object({ label: z.string() })),
  watches: z.number().int().nonnegative(),
  note: z.string().nullable(),
  proposedTmdbId: z.number().int().nullable(),
  candidates: z.array(identifyCandidateSchema),
})

export const identifyQueueSchema = z.object({
  items: z.array(identifyQueueItemSchema),
  total: z.number().int().nonnegative(),
})

export const identifySearchSchema = z.object({
  query: z.string(),
  candidates: z.array(identifyCandidateSchema),
  /** Batch Y5: TMDB's series for the same words, which a copy can move to. Optional (#205). */
  seriesCandidates: z.array(identifyCandidateSchema).optional(),
})

export const identifyDecisionSchema = z.object({
  movieId: z.string().uuid(),
  outcome: z.enum(['identified', 'merged', 'set_aside', 'skipped', 'waiting', 'kept', 'moved']),
  title: z.string(),
})

/** Where a doubt about an identified film came from — Batch X9. */
export const doubtSourceSchema = z.enum(['recheck', 'specs', 'review'])

/** An identified film that may be the wrong one, with the evidence — Batch X9. */
export const identifyDoubtSchema = z.object({
  doubtId: z.string().uuid(),
  movieId: z.string().uuid(),
  title: z.string(),
  year: z.number().int().nullable(),
  /** The film it is identified as now. */
  tmdbId: z.number().int().positive(),
  posterPath: z.string().nullable(),
  source: doubtSourceSchema,
  note: z.string(),
  evidence: z.array(z.string()),
  /** The copy the doubt names, or the film's copies when it names none. */
  discs: z.array(z.object({ label: z.string() })),
  copies: z.number().int().nonnegative(),
  watches: z.number().int().nonnegative(),
  collectionItemId: z.string().uuid().nullable(),
  candidates: z.array(identifyCandidateSchema),
  proposedTmdbId: z.number().int().nullable(),
  /** What to search TMDB for first. */
  searchHint: z.string(),
  raisedAt: z.string(),
})

/** Where a moved copy went, and the audit row that undoes the move — Batch X9. */
export const moveCopySchema = z.object({
  movieId: z.string().uuid(),
  title: z.string(),
  year: z.number().int().nullable(),
  /** The collection had no such film, so the move made one. */
  created: z.boolean(),
  actionId: z.string().uuid(),
})

export const identifyDoubtsSchema = z.object({
  items: z.array(identifyDoubtSchema),
  total: z.number().int().nonnegative(),
  // Batch Y6: the films the doubts are about, equal to the Archive's "In doubt (N)". Optional
  // so an API from before Y6 still parses.
  films: z.number().int().nonnegative().optional(),
})

export const recentIdentificationSchema = z.object({
  actionId: z.string().uuid(),
  at: z.string(),
  by: z.string().nullable(),
  movieId: z.string().uuid(),
  replaced: z.string(),
  title: z.string(),
  year: z.number().int().nullable(),
  how: z.string(),
  merged: z.boolean(),
  undone: z.boolean(),
})

export const recentIdentificationsSchema = z.object({
  items: z.array(recentIdentificationSchema),
})

export type IdentifyRun = z.infer<typeof identifyRunSchema>
export type IdentifyOverview = z.infer<typeof identifyOverviewSchema>
export type FilmInCollection = z.infer<typeof filmInCollectionSchema>
export type IdentifyCandidate = z.infer<typeof identifyCandidateSchema>
export type IdentifyQueueItem = z.infer<typeof identifyQueueItemSchema>
export type IdentifyQueue = z.infer<typeof identifyQueueSchema>
export type IdentifySearch = z.infer<typeof identifySearchSchema>
export type IdentifyDecision = z.infer<typeof identifyDecisionSchema>
export type IdentifyDoubt = z.infer<typeof identifyDoubtSchema>
export type IdentifyDoubts = z.infer<typeof identifyDoubtsSchema>
export type MoveCopy = z.infer<typeof moveCopySchema>
export type IdentificationDoubt = z.infer<typeof identificationDoubtSchema>
export type RecentIdentification = z.infer<typeof recentIdentificationSchema>
export type RecentIdentifications = z.infer<typeof recentIdentificationsSchema>

export type SpecCoverage = z.infer<typeof specCoverageSchema>
export type SpecRun = z.infer<typeof specRunSchema>
export type SpecBackfill = z.infer<typeof specBackfillSchema>
export type SpecCandidate = z.infer<typeof specCandidateSchema>
export type SpecQueueItem = z.infer<typeof specQueueItemSchema>
export type SpecQueue = z.infer<typeof specQueueSchema>
export type SpecShelf = z.infer<typeof specShelfSchema>
export type SpecStandardResult = z.infer<typeof specStandardResultSchema>
export type SpecSkipped = z.infer<typeof specSkippedSchema>
export type SpecDecision = z.infer<typeof specDecisionSchema>
export type SpecBatchStart = z.infer<typeof specBatchStartSchema>

export type CopyValuation = z.infer<typeof copyValuationSchema>
export type ValuationRun = z.infer<typeof valuationRunSchema>
export type UsedSalesRun = z.infer<typeof usedSalesRunSchema>
export type UsedSalesStart = z.infer<typeof usedSalesStartSchema>
export type CollectionValue = z.infer<typeof collectionValueSchema>
export type ValuationStart = z.infer<typeof valuationStartSchema>
export type TrialFilm = z.infer<typeof trialFilmSchema>
export type TrialSummary = z.infer<typeof trialSummarySchema>
export type BidTrialReport = z.infer<typeof bidTrialReportSchema>
export type BidTrial = z.infer<typeof bidTrialSchema>
export type BidTrialStart = z.infer<typeof bidTrialStartSchema>

// ---------------------------------------------------------------------------
// Barcode scanning (Batch 24) — §3.3, §3.4
// ---------------------------------------------------------------------------

/** One possible film for a scanned code.
 *
 *  **A candidate is never an answer.** §3.4 requires a confirmation step and the batch's
 *  risk note expects wrong-edition matches, so `confidence` orders this list and does
 *  nothing else. `evidence` is what makes a confirmation informed rather than a tap. */
export const barcodeCandidateSchema = z.object({
  title: z.string().min(1),
  source: z.enum(['cache', 'collection', 'ebay', 'tmdb', 'manual']),
  confidence: z.number().min(0).max(1),
  movieId: z.string().uuid().nullable(),
  tmdbId: z.number().int().nullable(),
  year: z.number().int().nullable(),
  posterPath: z.string().nullable(),
  evidence: z.string().nullable(),
})

export const barcodeLookupSchema = z.object({
  barcode: z.string().min(1),
  /** Which leg of the chain answered, or null when none did — §3.4's "unknown UPCs
   *  prompt manual search". Null is a result, not an error. */
  source: z.enum(['cache', 'collection', 'ebay', 'tmdb', 'manual']).nullable(),
  /** True when the code matches a disc already owned — the single most useful fact a
   *  scan can produce while standing in a shop. */
  alreadyOwned: z.boolean(),
  candidates: z.array(barcodeCandidateSchema),
  /** AI4 (#406): the format codes the add form ticks, or none: an owned copy's, or the one
   *  two-thirds of the shop listings name. Defaulted, as #205 explains. */
  formats: z.array(z.string()).default([]),
})

export type BarcodeCandidate = z.infer<typeof barcodeCandidateSchema>
export type BarcodeLookup = z.infer<typeof barcodeLookupSchema>

// ---------------------------------------------------------------------------
// Deals feed (Batch 22) — §5.9, §5.10
// ---------------------------------------------------------------------------

/** One discounted disc from a retailer's own sale page.
 *
 *  **`discountPercent` is arithmetic on the two prices, never a badge read off the page.**
 *  The batch's risk note is that a layout change stores a plausible wrong discount; a
 *  figure derived from two prices that each passed a shape check cannot be a "save 70%"
 *  banner that happened to match a selector. */
export const dealSchema = z.object({
  id: z.string().uuid(),
  retailer: z.string().min(1),
  title: z.string().min(1),
  url: z.string().min(1),
  imageUrl: z.string().nullable(),
  formatCode: z.string().nullable(),
  price: z.string(),
  wasPrice: z.string().nullable(),
  currency: z.string().min(1),
  discountPercent: z.number().int().nullable(),
  /** AG6 (MK53-04): whether `discountPercent` may be shown. An eBay find's figure must rest
   *  on 5 or more asks or 3 or more sales; below that the card says "under the few asks
   *  seen". Always true for a shop's deal. Defaulted so the page parses an API a deploy
   *  behind, as before AG6. */
  discountBacked: z.boolean().default(true),
  /** Null when the title matched no catalogued film. Such a deal is still shown — it is
   *  the evidence the matcher needs work, and hiding it would make a broken matcher look
   *  like a quiet sale page. */
  movieId: z.string().uuid().nullable(),
  tmdbId: z.number().int().nullable(),
  posterPath: z.string().nullable(),
  genres: z.array(z.string()),
  firstSeenAt: z.string(),
  lastSeenAt: z.string(),
  /** Batch V8, eBay finds only: the parts `wasPrice` averages, eBay's figure (asking
   *  prices, before postage) first, then each shop's recent price. Null for a shop's own
   *  deal. Defaulted, as is the next, so the page parses an API without them yet. */
  usualSources: z
    .array(z.object({ source: z.string().min(1), price: z.string().min(1) }))
    .nullable()
    .default(null),
  /** eBay's own sold listings for the find's film and format. */
  soldListingsUrl: z.string().min(1).nullable().default(null),
  /** Batch X1, eBay finds only: the listing's own condition ("Very good"), and how many
   *  asking prices stand behind `wasPrice`. Null for a shop's deal and older finds;
   *  defaulted so the page parses an API a deploy behind. */
  condition: z.string().min(1).nullable().default(null),
  usualListings: z.number().int().nonnegative().nullable().default(null),
})

/** Batch X2: a source of deals and when it last answered, for the empty page's words. */
export const dealSourceSchema = z.object({
  name: z.string().min(1),
  lastAnsweredAt: z.string().nullable(),
})

export const dealListSchema = z.object({
  items: z.array(dealSchema),
  total: z.number().int().nonnegative(),
  sources: z.array(dealSourceSchema).default([]),
  /** The vocabulary present in the unfiltered feed, so §5.10's filters never offer a
   *  choice that matches nothing. */
  retailers: z.array(z.string()),
  genres: z.array(z.string()),
})

export const dealsRunSchema = z.object({
  dryRun: z.boolean(),
  /** §5.9's three numbers, so the acceptance can be read off the response rather than
   *  inferred: "≥ 20 rows", "from ≥ 3 retailers", "skip already-owned verified". */
  written: z.number().int().nonnegative(),
  retailersWithDeals: z.number().int().nonnegative(),
  skippedOwned: z.number().int().nonnegative(),
  outcomes: z.array(
    z.object({
      retailer: z.string().min(1),
      ok: z.boolean(),
      found: z.number().int().nonnegative(),
      kept: z.number().int().nonnegative(),
      skippedOwned: z.number().int().nonnegative(),
      rejected: z.number().int().nonnegative(),
      matched: z.number().int().nonnegative(),
      /** Batch 22b. Cards on the sale page at a single price: listed, not discounted, and
       *  not a failure. Defaulted so an API a deploy behind still parses. */
      notDiscounted: z.number().int().nonnegative().default(0),
      /** Why the page as a whole was refused. A page-level failure discards every card,
       *  so this separates "a quiet sale" from "the selectors have moved". */
      pageReasons: z.array(z.string()),
      /** Batch 22b. Why the first few rejected cards were rejected. */
      rejectedReasons: z.array(z.string()).default([]),
      error: z.string().nullable(),
    }),
  ),
})

export type Deal = z.infer<typeof dealSchema>
export type DealList = z.infer<typeof dealListSchema>
export type DealsRun = z.infer<typeof dealsRunSchema>

// ---------------------------------------------------------------------------
// Navigation shape (Batch S3) — snag 5, `DECISIONS.md` #154
// ---------------------------------------------------------------------------

/** How many rows stand behind each destination that hides itself when empty.
 *
 *  Counts rather than booleans: a boolean answers "show this?" and nothing else, while a
 *  count lets the sidebar show a number later without a second endpoint — and makes a
 *  wrong answer legible in the response instead of opaque. */
export const navSectionsSchema = z.object({
  boxSets: z.number().int().nonnegative(),
  collections: z.number().int().nonnegative(),
  deals: z.number().int().nonnegative(),
  loans: z.number().int().nonnegative(),
})

export type NavSections = z.infer<typeof navSectionsSchema>

// ---------------------------------------------------------------------------
// Watch history sync (Batch S5) — snag 10a, `DECISIONS.md` #156, #158, #159
// ---------------------------------------------------------------------------

/** One sync run.
 *
 *  `startedAt` is the field the panel exists to show. The diary feed returns 50 entries
 *  and no more, and Mark cycles his in about eight weeks — so a sync that quietly stopped
 *  running would lose history *without ever failing*, and "when did this last run" is a
 *  correctness property rather than a nicety. A failed run still answers it; `error`
 *  says why it failed. */
export const syncRunSchema = z.object({
  id: z.string(),
  startedAt: z.string(),
  finishedAt: z.string().nullable(),
  trigger: z.string(),
  entries: z.number().int().nonnegative(),
  written: z.number().int().nonnegative(),
  alreadyImported: z.number().int().nonnegative(),
  ambiguous: z.number().int().nonnegative(),
  notInCollection: z.number().int().nonnegative(),
  error: z.string().nullable(),
})

export const watchHistoryStatusSchema = z.object({
  /** Null until this person supplies one — the panel says so rather than offering a
   *  button that cannot work. A **public username**, never a credential. */
  letterboxdUsername: z.string().nullable(),
  lastSync: syncRunSchema.nullable(),
  watchCount: z.number().int().nonnegative(),
})

export const syncResponseSchema = z.object({
  run: syncRunSchema,
  /** Offered, never guessed — each described so a person can settle it. */
  ambiguities: z.array(z.string()),
  /** The feed came back at its 50-entry cap, so entries may have fallen off the end
   *  since the last sync. A cadence warning, not a failure. */
  feedWasFull: z.boolean(),
})

export type SyncRun = z.infer<typeof syncRunSchema>
export type WatchHistoryStatus = z.infer<typeof watchHistoryStatusSchema>
export type SyncResponse = z.infer<typeof syncResponseSchema>

// ---------------------------------------------------------------------------
// eBay price alerts (Batch T8a) — `DECISIONS.md` #203, #216
// ---------------------------------------------------------------------------

/** One person's price alert: on one eBay listing, or on any UK Buy It Now copy of a film on
 *  a format. Money arrives as strings, as everywhere else. */
export const ebayTargetSchema = z.object({
  id: z.string().uuid(),
  kind: z.enum(['listing', 'search']),
  /** `met`: a listing reached its target and is not checked again until the target
   *  changes. A saved search stays `watching`. `ended`: eBay no longer has the listing. */
  status: z.enum(['watching', 'met', 'ended']),
  title: z.string(),
  movieId: z.string().uuid().nullable(),
  formatCode: z.enum(['4k_uhd', 'blu_ray', 'dvd']).nullable(),
  targetPrice: z.string(),
  currency: z.string(),
  url: z.string().nullable(),
  imageUrl: z.string().nullable(),
  /** An auction with no Buy It Now: `currentPrice` is the current bid. */
  isAuction: z.boolean(),
  currentPrice: z.string().nullable(),
  currentPostage: z.string().nullable(),
  /** The listing the last check found: for a saved search, the cheapest copy. */
  currentUrl: z.string().nullable(),
  endsAt: z.string().nullable(),
  lastCheckedAt: z.string().nullable(),
  metAt: z.string().nullable(),
  lastError: z.string().nullable(),
  createdAt: z.string(),
})

/** The latest scheduled pass. Null until the schedule is switched on. */
export const ebayWatchRunSchema = z.object({
  status: z.enum(['running', 'finished', 'budget_spent', 'stopped', 'abandoned']),
  startedAt: z.string(),
  finishedAt: z.string().nullable(),
  targetsChecked: z.number().int().nonnegative(),
  dealsFound: z.number().int().nonnegative(),
  /** Batch X2: new listings this pass read, and passes in a row (this one included) that
   *  read none. Defaulted so the page parses an API a deploy behind. */
  listingsSeen: z.number().int().nonnegative().default(0),
  emptyInARow: z.number().int().nonnegative().default(0),
})

export const ebayTargetsSchema = z.object({
  items: z.array(ebayTargetSchema),
  lastRun: ebayWatchRunSchema.nullable(),
})

export type EbayTarget = z.infer<typeof ebayTargetSchema>
export type EbayWatchRun = z.infer<typeof ebayWatchRunSchema>
export type EbayTargets = z.infer<typeof ebayTargetsSchema>

// ---------------------------------------------------------------------------
// Connect eBay (Batch T8b) — `DECISIONS.md` #216, #227, #245: each person's own eBay
// ---------------------------------------------------------------------------

/** Whether connecting is set up, whether this person is connected, and as whom. The
 *  account's name is read live from eBay and never stored. */
export const ebayAccountSchema = z.object({
  configured: z.boolean(),
  missing: z.array(z.string()),
  connected: z.boolean(),
  accountName: z.string().nullable(),
  connectedAt: z.string().nullable(),
  note: z.string().nullable(),
})

export const ebayConnectStartSchema = z.object({
  /** eBay's own consent page: the browser goes there, never the API. */
  authorizeUrl: z.string().url().startsWith('https://auth.ebay.com/'),
})

export const ebayListingSchema = z.object({
  itemId: z.string().min(1),
  title: z.string().min(1),
  url: z.string().url(),
  price: z.string().nullable(),
  currency: z.string().nullable(),
  postage: z.string().nullable(),
  isAuction: z.boolean(),
  bidCount: z.number().int().nonnegative().nullable(),
  endsAt: z.string().nullable(),
})

export const ebaySavedSearchSchema = z.object({
  name: z.string().min(1),
  keywords: z.string().nullable(),
  url: z.string().url().nullable(),
})

export const ebaySoldSchema = z.object({
  itemId: z.string().min(1),
  title: z.string().min(1),
  url: z.string().url(),
  price: z.string().nullable(),
  currency: z.string().nullable(),
  soldAt: z.string().nullable(),
})

export const ebayWatchingSchema = z.object({
  items: z.array(ebayListingSchema),
  savedSearches: z.array(ebaySavedSearchSchema),
  totalItems: z.number().int().nonnegative(),
  fetchedAt: z.string(),
})

export const ebaySellingSchema = z.object({
  active: z.array(ebayListingSchema),
  sold: z.array(ebaySoldSchema),
  totalActive: z.number().int().nonnegative(),
  totalSold: z.number().int().nonnegative(),
  fetchedAt: z.string(),
})

export type EbayAccount = z.infer<typeof ebayAccountSchema>
export type EbayConnectStart = z.infer<typeof ebayConnectStartSchema>
export type EbayListing = z.infer<typeof ebayListingSchema>
export type EbaySavedSearch = z.infer<typeof ebaySavedSearchSchema>
export type EbaySold = z.infer<typeof ebaySoldSchema>
export type EbayWatching = z.infer<typeof ebayWatchingSchema>
export type EbaySelling = z.infer<typeof ebaySellingSchema>

// ---------------------------------------------------------------------------
// Needs attention (Batch X2) — DS44-01, UX48-02: what has stopped, for Craig; App rows in
// his Needs you since AF1 (#372)
// ---------------------------------------------------------------------------

export const attentionItemSchema = z.object({
  key: z.string().min(1),
  /** The problem in words: "No eBay listings read in the last 6 scans (since 9 Oct)." */
  message: z.string().min(1),
  /** When it first appeared; null for one worked out as the row is read. */
  since: z.string().nullable(),
  /** Batch X12a: set on a line a person sent with "Tell Craig", which Craig clears. Defaulted
   *  for an API without it yet. */
  noteId: z.string().uuid().nullable().default(null),
  /** AF1 (#372): on a line, who sent it and their words alone, so Needs you labels the row with
   *  them. Defaulted for an API without them yet. */
  fromProfileId: z.string().uuid().nullable().default(null),
  fromName: z.string().nullable().default(null),
  body: z.string().nullable().default(null),
})

export const attentionSchema = z.object({
  items: z.array(attentionItemSchema),
  /** When the daily check last ran; null before its first run. */
  checkedAt: z.string().nullable(),
})

export type AttentionItem = z.infer<typeof attentionItemSchema>
export type Attention = z.infer<typeof attentionSchema>

/** AG3 (UX54-02): what the person signed in is told about their own phone: `noDevice` when no
 *  device holds a live subscription, `undelivered` when every notification of the last three days
 *  that looked for a phone failed to reach one, null while it is getting them. For both people. */
export const ownAttentionSchema = z.object({
  notifications: z.enum(['noDevice', 'undelivered']).nullable(),
})
export type OwnAttention = z.infer<typeof ownAttentionSchema>

// AC1 (#335): Home's "Needs you", what the person signed in can act on now. The API decides
// who sees what from the loan rows; the web words each item and links to the exact place.
const needsYouDateSchema = z.string().regex(/^\d{4}-\d{2}-\d{2}$/)
/** AE8 (#355): whose item it is. The web says "You" on the reader's own and the other's name on
 *  theirs. Defaulted, so an answer from before AE8 still reads, every item the reader's own. */
export const needsYouOwnerSchema = z.object({ profileId: z.string().uuid(), name: z.string().min(1) })
export const needsYouItemSchema = z.object({
  /** `putBack`: back but not shelved. `handOver`: asked for and waiting. `overdue`: past its
   *  due date, or out 14 days or more with none. Cinema trips have their own list (AC5). */
  kind: z.enum(['putBack', 'handOver', 'overdue']),
  loanId: z.string().uuid(),
  movieId: z.string().uuid(),
  movieTitle: z.string().min(1),
  posterPath: z.string().nullable(),
  /** The copy's home position, where "Put back" shelves it unless changed. */
  locationLabel: z.string().min(1),
  /** Who has it, or who asked for it. */
  borrowerName: z.string().min(1),
  /** The reader is the borrower: "Give back" rather than "Ask them for it". */
  borrowerIsYou: z.boolean(),
  lentDate: needsYouDateSchema.nullable(),
  returnedDate: needsYouDateSchema.nullable(),
  neededBy: needsYouDateSchema.nullable(),
  dueDate: needsYouDateSchema.nullable(),
  /** Days past the due date, on an overdue item that has one. */
  daysOverdue: z.number().int().nonnegative().nullable(),
  /** Days since it went out, on an overdue item. */
  daysOut: z.number().int().nonnegative().nullable(),
  /** AE8: a shelf job is each keeper's own; a loan the other keeper borrowed, or a request the
   *  reader made, is the other keeper's. */
  owner: needsYouOwnerSchema.nullable().default(null),
})
/** AC2: the reader's next planned movie night, for the top of Home. */
export const nextScreeningSchema = z.object({
  sessionId: z.string().uuid(),
  plannedStart: z.string().datetime({ offset: true }),
  /** Everyone else in it, by name. */
  withNames: z.array(z.string().min(1)),
  /** The film everyone who is in has picked, once they have, and whether it is settled (AL4). */
  matchTitle: z.string().min(1).nullable().default(null),
  settled: z.boolean().default(false),
})
/** AC5 (#345): what the live programme says about a trip's showing when it is not simply listed.
 *  `withdrawn` also covers a showing gone from the programme or moved to another time. */
export const tripShowingFlagSchema = z.enum(['unconfirmed', 'withdrawn', 'cancelled'])
const tripUtcSchema = z.string().datetime({ offset: true })
/** Why a notification has not reached somebody, or would not as it happens. */
export const whyNotToldSchema = z.enum(['quietHours', 'dailyRoundUp', 'noPhone', 'switchedOff', 'cannotReach', 'waiting'])
/** AL3 (#422): what became of asking somebody to a night or a trip. `held`: `at` is the soonest
 *  it goes out. `cannotReach` is every reason that is not the others' business. */
export const toldSchema = z.object({
  state: z.enum(['told', 'held', 'notTold']),
  at: tripUtcSchema.nullable().default(null),
  why: whyNotToldSchema.nullable().default(null),
})
/** AC5 (#345): a cinema trip only the reader can act on. `tripInvite`: waiting for their reply.
 *  To the proposer, `tripSuggestion`: an invitee suggests another time; `tripWithdrawn`: the
 *  cinema no longer lists the trip's time. The web words each one. */
export const needsYouTripItemSchema = z.object({
  kind: z.enum(['tripInvite', 'tripSuggestion', 'tripWithdrawn']),
  tripId: z.string().uuid(),
  filmTitle: z.string(),
  posterPath: z.string().nullable(),
  venueName: z.string(),
  venueTimezone: z.string(),
  startsAtUtc: tripUtcSchema,
  proposerName: z.string(),
  /** Who suggests another time, on a `tripSuggestion`. */
  fromName: z.string().nullable().default(null),
  /** Why, on a `tripWithdrawn`. */
  flag: tripShowingFlagSchema.nullable().default(null),
  /** AE8: the invitee's reply, or the proposer's to deal with. Another keeper's item shows only
   *  on a trip the reader is on, and only its owner acts on it. */
  owner: needsYouOwnerSchema.nullable().default(null),
  /** AL3: on another keeper's `tripInvite`, whether they have been told of it. */
  told: toldSchema.nullable().default(null),
})
/** AC5 (#345): the reader's next trip they proposed or are going on, for Home's top slot when it
 *  is sooner than their next planned screening. */
export const nextTripSchema = z.object({
  tripId: z.string().uuid(),
  filmTitle: z.string(),
  venueName: z.string(),
  venueTimezone: z.string(),
  startsAtUtc: tripUtcSchema,
  /** Everyone else going, the proposer first. */
  withNames: z.array(z.string()),
  /** AN1 (#430): how many of the people going (the proposer counted) have said they have a ticket
   *  for this time. */
  ticketsBooked: z.number().int().nonnegative().default(0),
  peopleGoing: z.number().int().min(1).default(1),
})
// AD1: explicit review observations; answers do not correct catalogue records. The admin assigns
// these three.
export const assignableKindSchema = z.enum(['titanic_disc', 'wanted_identity', 'shetland_series'])
// AI3 (#406): a doubtful Letterboxd diary line, asked of its own person, whose film tap records the
// watch (an entry) or moves it (a correction). Seeded from the diary, never assigned by hand.
export const reviewKindSchema = z.enum([...assignableKindSchema.options, 'diary_entry', 'diary_correction'])
// AG5: a want question's choices are the years its shop listings name, so any year is an answer
// in shape; the API keeps it to the row's own choices. AI3: a diary question's are film1–film3,
// for the films it offers, and none.
export const reviewAnswerSchema = z
  .string()
  .regex(/^(use_series|keep_separate|unsure|none|film[1-3]|(19|20)\d{2})$/)
export const reviewAssignmentSchema = z.object({
  kind: assignableKindSchema,
  targetId: z.string().uuid(),
  assignedTo: z.string().uuid(),
  expectedFingerprint: z.string().regex(/^[a-f0-9]{64}$/),
})
export const reviewProposalSchema = reviewAssignmentSchema.extend({ title: z.string() })
/** AG5: a want whose shop listings name another film's year, and what it would ask. */
export const wantProposalSchema = reviewProposalSchema.extend({
  question: z.string(),
  choices: z.array(z.object({ value: reviewAnswerSchema, label: z.string() })),
  assigneeName: z.string(),
})
export const assignedReviewSchema = z.object({
  id: z.string().uuid(),
  kind: reviewKindSchema,
  targetId: z.string().uuid(),
  assignedTo: z.string().uuid(),
  assigneeName: z.string(),
  movieId: z.string().uuid().nullable(),
  title: z.string(),
  question: z.string(),
  evidence: z.string(),
  choices: z.array(z.object({ value: reviewAnswerSchema, label: z.string() })),
  revision: z.number().int().positive(),
  answer: reviewAnswerSchema.nullable(),
  answeredAt: tripUtcSchema.nullable(),
  status: z.enum(['open', 'answered', 'changed', 'resolved', 'closed']),
  canAnswer: z.boolean(),
  /** AH2 (#401): the admin closed it, which is not deleting it: when, and by whom. Defaulted,
   *  so the page parses an API without them yet. */
  closedAt: tripUtcSchema.nullable().default(null),
  closedByName: z.string().nullable().default(null),
  /** The admin may close an answered or changed question, and reopen a closed one. */
  canClose: z.boolean().default(false),
  canReopen: z.boolean().default(false),
})
export const assignedReviewListSchema = z.array(assignedReviewSchema)
export const reviewProposalListSchema = z.array(reviewProposalSchema)
export const wantProposalListSchema = z.array(wantProposalSchema)
export type AssignedReview = z.infer<typeof assignedReviewSchema>
export type ReviewProposal = z.infer<typeof reviewProposalSchema>
export type WantProposal = z.infer<typeof wantProposalSchema>
export type ReviewAnswer = z.infer<typeof reviewAnswerSchema>
export type ReviewKind = z.infer<typeof reviewKindSchema>

/** AL3 (#422): an open movie night the reader was asked to and has not opened. */
export const nightInviteSchema = z.object({
  sessionId: z.string().uuid(),
  fromName: z.string().min(1),
  /** Everyone else on it. */
  withNames: z.array(z.string().min(1)),
  films: z.number().int().nonnegative(),
  /** The first three on its list that have one. */
  posters: z.array(z.string()).default([]),
  plannedStart: tripUtcSchema.nullable().default(null),
  createdAt: tripUtcSchema,
  /** AL4: the film, once one is settled on. */
  settledOn: z.string().nullable().default(null),
})
/** AL3 (#422): the newest open night the reader started or has opened, from its time on. */
export const nightInProgressSchema = z.object({
  sessionId: z.string().uuid(),
  withNames: z.array(z.string().min(1)),
  films: z.number().int().nonnegative(),
  yourPicks: z.number().int().nonnegative(),
  /** AL4: where it has got to. */
  state: z.enum(['choosing', 'done', 'match', 'closest', 'settled']).default('choosing'),
  matchTitle: z.string().min(1).nullable().default(null),
  plannedStart: tripUtcSchema.nullable().default(null),
  createdAt: tripUtcSchema,
  /** How many more are in progress. */
  others: z.number().int().nonnegative().default(0),
})

/** AL5 (#422): a settled night whose evening has gone, to say "Did you watch it?" of. */
/** AO1 (#434): a film a night nobody settled asks about, the morning after. */
export const watchChoiceSchema = z.object({
  suggestionId: z.string().uuid(),
  movieId: z.string().uuid().nullable().default(null),
  title: z.string().min(1),
  posterPath: z.string().nullable().default(null),
})

export const didYouWatchSchema = z.object({
  sessionId: z.string().uuid(),
  movieId: z.string().uuid().nullable().default(null),
  title: z.string().min(1),
  posterPath: z.string().nullable().default(null),
  /** The evening it was for, in London. */
  day: needsYouDateSchema,
  plannedStart: tripUtcSchema.nullable().default(null),
  /** Everyone else who was in, and which of them watched it. */
  withNames: z.array(z.string().min(1)),
  watchedNames: z.array(z.string().min(1)).default([]),
  /** Whether the reader answers only for themselves. */
  justYou: z.boolean().default(false),
  /** AO1 (#434), a night nobody settled: the films to say which of. `title` names them all. */
  choices: z.array(watchChoiceSchema).default([]),
})

/** AN2 (#430): a trip whose showing has gone, asked as a night is: the same words, with the trip's
 *  id, its venue, and the showing's date and time. */
export const tripDidYouWatchSchema = didYouWatchSchema.omit({ sessionId: true }).extend({
  tripId: z.string().uuid(),
  plannedStart: tripUtcSchema,
  venueName: z.string(),
})

export const needsYouSchema = z.object({
  reviews: assignedReviewListSchema.default([]),
  /** Most pressing first; empty when there is nothing to do. */
  items: z.array(needsYouItemSchema),
  /** AC2. Defaulted, so this build still reads an API from before it. */
  nextScreening: nextScreeningSchema.nullable().default(null),
  /** AC5: trips the reader can act on, soonest showing first; shown before the disc items. A
   *  field of its own, so a build from before AC5 still reads this answer. Defaulted, so this
   *  build reads an answer cached before AC5. */
  trips: z.array(needsYouTripItemSchema).default([]),
  /** AC5: the next trip, for Home's top slot. Defaulted as `trips` is. */
  nextTrip: nextTripSchema.nullable().default(null),
  /** AL3 (#422): nights the reader was asked to, until they open them; then one in progress. */
  nightInvites: z.array(nightInviteSchema).default([]),
  nightInProgress: nightInProgressSchema.nullable().default(null),
  /** AL5 (#422): settled nights to say whether they watched the film of, the newest first. */
  didYouWatch: z.array(didYouWatchSchema).default([]),
  /** AN2 (#430): trips to ask it of, the latest showing first. */
  tripDidYouWatch: z.array(tripDidYouWatchSchema).default([]),
})

export type NeedsYouItem = z.infer<typeof needsYouItemSchema>
export type NeedsYouOwner = z.infer<typeof needsYouOwnerSchema>
export type NeedsYou = z.infer<typeof needsYouSchema>
export type NextScreening = z.infer<typeof nextScreeningSchema>
export type NeedsYouTripItem = z.infer<typeof needsYouTripItemSchema>
export type NextTrip = z.infer<typeof nextTripSchema>
export type WhyNotTold = z.infer<typeof whyNotToldSchema>
export type Told = z.infer<typeof toldSchema>
export type NightInvite = z.infer<typeof nightInviteSchema>
export type NightInProgress = z.infer<typeof nightInProgressSchema>
export type DidYouWatch = z.infer<typeof didYouWatchSchema>
export type WatchChoice = z.infer<typeof watchChoiceSchema>
export type TripDidYouWatch = z.infer<typeof tripDidYouWatchSchema>
export type TripShowingFlag = z.infer<typeof tripShowingFlagSchema>

// AA6: one ephemeral Archive draw; null means that this run has exhausted its pool.
export const luckyFilmSchema = z.object({ film: movieListItemSchema.nullable() })
export type LuckyFilm = z.infer<typeof luckyFilmSchema>

// AB6: stored programmes, with certainty independent of original year/ownership.
export const cinemaReleaseCategorySchema = z.enum(['newRelease', 'olderFilm', 'unclassified'])
const cinemaUtcSchema = z.string().datetime({ offset: true })
const cinemaDateSchema = z.string().regex(/^\d{4}-\d{2}-\d{2}$/)
const cinemaCoverageSchema = z.object({
  localDate: cinemaDateSchema,
  status: z.enum(['notEnabled', 'unavailable', 'failed', 'empty', 'partial', 'healthy', 'stale']),
  observed: z.boolean(),
  complete: z.boolean(),
  lastAttemptUtc: cinemaUtcSchema.nullable(),
  lastSuccessUtc: cinemaUtcSchema.nullable(),
  sourceUpdateLabel: z.string().nullable(),
  upstreamUtc: cinemaUtcSchema.nullable(),
  upstreamAge: z.enum(['unknown', 'current', 'stale']),
  error: z.string().nullable(),
})
const cinemaShowingSchema = z.object({
  id: z.string().uuid(),
  venueId: z.string().uuid(),
  sourceTitle: z.string().min(1),
  startsAtUtc: cinemaUtcSchema,
  endsAtUtc: cinemaUtcSchema.nullable(),
  screen: z.string().nullable(),
  formats: z.array(z.string()),
  releaseCategory: cinemaReleaseCategorySchema,
  sourceReleaseDate: cinemaDateSchema.nullable(),
  reissue: z.boolean().nullable(),
  categoryConfidence: z.enum(['verified', 'unverified']),
  categoryEvidence: z.object({ sourceUrl: z.string().url().nullable(), description: z.string() }),
  /** AC3 (#335): the run's reason in words, "UK release 1975 · rerun". Defaulted for an API
   *  from before AC3. */
  categoryReason: z.string().nullable().default(null),
  confirmation: z.enum(['confirmed', 'unconfirmed']),
  lastSeenUtc: cinemaUtcSchema,
  observationStale: z.boolean(),
  upstreamAge: z.enum(['unknown', 'current', 'stale']),
  bookingUrl: z.string().url().nullable(),
})
export const cinemaProgrammeResponseSchema = z.object({
  generatedAtUtc: cinemaUtcSchema,
  window: z.object({ dateFrom: cinemaDateSchema, dateTo: cinemaDateSchema }),
  venues: z.array(z.object({
    id: z.string().uuid(),
    slug: z.string().min(1),
    name: z.string().min(1),
    source: z.string().min(1),
    sourceUrl: z.string().url(),
    officialUrl: z.string().url(),
    collectionEnabled: z.boolean(),
    coverage: z.array(cinemaCoverageSchema),
  })),
  films: z.array(z.object({
    id: z.string().min(1),
    title: z.string().min(1),
    movieId: z.string().uuid().nullable(),
    originalYear: z.number().int().nullable(),
    yearConfidence: z.enum(['verified', 'unverified']),
    /** AC3 (#335): `review` waits for Craig's review list; `event` is never one film. */
    identityStatus: z.enum(['verified', 'unverified', 'conflict', 'review', 'event']),
    owned: z.boolean().nullable(),
    watched: z.boolean().nullable(),
    showings: z.array(cinemaShowingSchema),
  })),
  categoryCounts: z.object({
    newRelease: z.number().int().nonnegative(),
    olderFilm: z.number().int().nonnegative(),
    unclassified: z.number().int().nonnegative(),
  }),
  matchedShowingCount: z.number().int().nonnegative(),
  returnedShowingCount: z.number().int().nonnegative(),
  truncated: z.boolean(),
  selectionComplete: z.boolean(),
})
export type CinemaProgrammeResponse = z.infer<typeof cinemaProgrammeResponseSchema>

// AC3 (#335): programme films the rule could not settle alone, for Craig's review.
export const cinemaReviewListSchema = z.object({
  items: z.array(z.object({
    key: z.string().min(1),
    title: z.string().min(1),
    sourceTitles: z.array(z.string().min(1)),
    venues: z.array(z.string().min(1)),
    futureShowings: z.number().int().nonnegative(),
    reason: z.string().min(1),
    candidates: z.array(z.object({
      tmdbId: z.number().int().positive(),
      title: z.string().min(1),
      year: z.number().int().nullable(),
      posterPath: z.string().nullable(),
      voteCount: z.number().int().nonnegative(),
    })),
  })),
})
export type CinemaReviewList = z.infer<typeof cinemaReviewListSchema>
export type CinemaReviewItem = CinemaReviewList['items'][number]

// AC4: At the cinema, film first. A film is one TMDB film across every cinema and listing title
// (AC3); anything not linked to one stays its cinema's own listing, never merged on the title.
const cinemaVenueSchema = cinemaProgrammeResponseSchema.shape.venues.element
/** The film page's stable address: `tmdb-603`, or `listing-<uuid>` for a cinema's listing that
 *  is not one film yet, which opens the film once it is linked. */
export const cinemaFilmKeySchema = z.string().regex(/^(tmdb-\d+|movie-[0-9a-f-]{36}|imdb-tt\d{7,10}|listing-[0-9a-f-]{36})$/)
export const cinemaFilmKindSchema = z.enum(['film', 'listing', 'event'])
const cinemaFilmFactsSchema = z.object({
  key: cinemaFilmKeySchema,
  /** `film`: linked to one film. `listing`: not matched to a film yet. `event`: never one film. */
  kind: cinemaFilmKindSchema,
  title: z.string().min(1),
  /** Every title the cinemas list it under. */
  sourceTitles: z.array(z.string().min(1)),
  posterPath: z.string().nullable(),
  tmdbId: z.number().int().positive().nullable(),
  movieId: z.string().uuid().nullable(),
  originalYear: z.number().int().nullable(),
  yearConfidence: z.enum(['verified', 'unverified']),
  directors: z.array(z.string().min(1)),
  runtimeMinutes: z.number().int().positive().nullable(),
  identityStatus: z.enum(['verified', 'unverified', 'conflict', 'review', 'event']),
  /** Why a listing is not one film: "not yet looked up on TMDB". */
  identityReason: z.string().nullable(),
  owned: z.boolean().nullable(),
  watched: z.boolean().nullable(),
  /** AE6 (#355): the film's IMDb id when one is known; null for a listing or an event. Defaulted,
   *  so a list saved before it still reads, with no IMDb link. */
  imdbId: z.string().regex(/^tt\d{7,10}$/).nullable().default(null),
})
/** AE5 (#355): one showing in a slot, with its format and ticket link, for the day view's chips.
 *  The link is the programme's own, present only while AB7's rule allows it. */
export const cinemaSlotTimeSchema = z.object({
  at: cinemaUtcSchema,
  bookingUrl: z.string().nullable(),
  formats: z.array(z.string()),
})
/** One cinema's showings of a film on one day, in one run, still to start. */
export const cinemaFilmSlotSchema = z.object({
  venueId: z.string().uuid(),
  localDate: cinemaDateSchema,
  releaseCategory: cinemaReleaseCategorySchema,
  runReason: z.string().nullable(),
  startsAtUtc: z.array(cinemaUtcSchema).min(1),
  /** AE5. Defaulted, so a list saved before it still reads; the day view then has no chips. */
  times: z.array(cinemaSlotTimeSchema).default([]),
})
export const cinemaFilmsResponseSchema = z.object({
  generatedAtUtc: cinemaUtcSchema,
  window: z.object({ dateFrom: cinemaDateSchema, dateTo: cinemaDateSchema }),
  /** The last day of "This week": today and the six days after it. */
  thisWeekTo: cinemaDateSchema,
  venues: z.array(cinemaVenueSchema),
  films: z.array(cinemaFilmFactsSchema.extend({ slots: z.array(cinemaFilmSlotSchema) })),
  complete: z.boolean(),
  newThisWeek: z.array(z.object({
    key: cinemaFilmKeySchema, title: z.string(),
    firstListedAtUtc: cinemaUtcSchema, recognisedAtUtc: cinemaUtcSchema,
    isReturn: z.boolean(), runLabels: z.array(z.string()), runReasons: z.array(z.string()),
    card: cinemaFilmFactsSchema.extend({ slots: z.array(cinemaFilmSlotSchema) }).nullable(),
  })).optional(),
})
export const cinemaFilmDetailSchema = z.object({
  generatedAtUtc: cinemaUtcSchema,
  window: z.object({ dateFrom: cinemaDateSchema, dateTo: cinemaDateSchema }),
  thisWeekTo: cinemaDateSchema,
  film: cinemaFilmFactsSchema,
  venues: z.array(cinemaVenueSchema),
  /** Every showing across the nine, earliest first, with the programme's ticket-link rule. */
  showings: z.array(cinemaShowingSchema),
  /** Other films and listings of the same title: maybe the same film, maybe not. */
  alsoListed: z.array(z.object({
    key: cinemaFilmKeySchema,
    kind: cinemaFilmKindSchema,
    title: z.string().min(1),
    venueIds: z.array(z.string().uuid()),
    showingCount: z.number().int().nonnegative(),
  })),
})
export type CinemaFilms = z.infer<typeof cinemaFilmsResponseSchema>
export type CinemaFilmCard = CinemaFilms['films'][number]
export type CinemaFilmSlot = z.infer<typeof cinemaFilmSlotSchema>
export type CinemaSlotTime = z.infer<typeof cinemaSlotTimeSchema>
export type CinemaFilmDetail = z.infer<typeof cinemaFilmDetailSchema>

// AC5 (#345): cinema trips, members only. A trip keeps its showing as a snapshot; the flag and
// Check tickets come from the live programme row (`live`, `venue`) on every read, so the web
// draws the ticket link by AB7's own rule (`showingBooking`).
export const tripReplySchema = z.enum(['invited', 'going', 'notGoing', 'anotherTime'])
const tripPersonSchema = z.object({
  profileId: z.string().uuid(),
  displayName: z.string(),
  isYou: z.boolean(),
})
/** AL5 (#422): the day after a settled night, whether they watched it; since AN2 (#430), the morning
 *  after a cinema trip too. `movieNightWatchedSchema` is this. */
export const watchedSchema = z.object({
  /** The evening it was for, in London; a trip's showing date, by the cinema's clock. */
  day: z.string().regex(/^\d{4}-\d{2}-\d{2}$/),
  /** Whether it is still the reader's to say, and whether only for themselves: nobody else was in,
   *  or somebody has already answered for themselves alone. */
  asked: z.boolean(),
  justYou: z.boolean().default(false),
  /** Whether the reader watched it; null while nobody has said, and for somebody who was not in. */
  you: z.boolean().nullable().default(null),
  canUndo: z.boolean().default(false),
  /** Who watched it. */
  by: z.array(z.object({ id: z.string().uuid(), displayName: z.string().min(1) })).default([]),
  /** The reader's own viewing, for their stars: only on the night's own page. */
  viewing: z.object({
    id: z.string().uuid(),
    rating: z.number().min(0.5).max(5).nullable().default(null),
  }).nullable().default(null),
  /** AO1 (#434), a night nobody settled: the films to say which of; empty once one is said. */
  choices: z.array(watchChoiceSchema).default([]),
  /** Whether the film is the night's only match, taken as its film by rule. */
  byRule: z.boolean().default(false),
})

export const cinemaTripSchema = z.object({
  id: z.string().uuid(),
  /** The film page's address when proposed (a linked listing reads as its film). */
  filmKey: cinemaFilmKeySchema,
  filmTitle: z.string(),
  posterPath: z.string().nullable(),
  proposer: tripPersonSchema,
  /** `past` once the showing has started; cancelled and past trips are frozen. */
  status: z.enum(['upcoming', 'cancelled', 'past']),
  /** Named back by every reply and move, so a reply made against an old time is refused. */
  revision: z.number().int().min(1),
  showing: z.object({
    showingId: z.string().uuid().nullable(),
    venueId: z.string().uuid().nullable(),
    venueName: z.string(),
    venueTimezone: z.string(),
    startsAtUtc: tripUtcSchema,
    endsAtUtc: tripUtcSchema.nullable(),
    screen: z.string().nullable(),
    formats: z.array(z.string()),
    /** Null on a cancelled or past trip, and while the cinema lists the time as kept. */
    flag: tripShowingFlagSchema.nullable(),
    live: cinemaShowingSchema.nullable().default(null),
    venue: cinemaVenueSchema.nullable().default(null),
  }),
  /** By name; the proposer is not one of them. */
  invitees: z.array(tripPersonSchema.extend({
    reply: tripReplySchema,
    /** Named back when accepting or keeping this person's suggestion. */
    replyRevision: z.number().int().nonnegative(),
    repliedAtUtc: tripUtcSchema.nullable(),
    suggestion: z.object({
      showingId: z.string().uuid().nullable(),
      venueName: z.string(),
      startsAtUtc: tripUtcSchema,
      formats: z.array(z.string()),
      flag: tripShowingFlagSchema.nullable(),
    }).nullable(),
    /** AL3 (#422): whether they have been told, while their reply is awaited. */
    told: toldSchema.nullable().default(null),
  })),
  /** The proposer counts as going. */
  counts: z.object({
    going: z.number().int().min(1),
    notGoing: z.number().int().nonnegative(),
    anotherTime: z.number().int().nonnegative(),
    invited: z.number().int().nonnegative(),
  }),
  /** The reader's own reply; null for the proposer. */
  yourReply: tripReplySchema.nullable(),
  createdAtUtc: tripUtcSchema,
  movedAtUtc: tripUtcSchema.nullable(),
  cancelledAtUtc: tripUtcSchema.nullable(),
  /** AN1 (#430): who has said they have a ticket, by somebody's word (the cinema says nothing back):
   *  for the trip's time now (`current`), and for an earlier time not yet taken back. */
  tickets: z.array(tripPersonSchema.extend({
    /** Shared by the tickets one answer wrote; Undo names it. */
    answerId: z.string().uuid(),
    saidById: z.string().uuid().nullable(),
    saidByName: z.string().nullable(),
    saidByYou: z.boolean(),
    forEveryone: z.boolean(),
    current: z.boolean(),
    /** The time it is for, as the trip had it then. */
    startsAtUtc: tripUtcSchema,
    venueName: z.string(),
  })).default([]),
  /** AN2 (#430): from six the morning after, whether they watched it; only on one trip read alone. */
  watched: watchedSchema.nullable().default(null),
})
export const cinemaTripListSchema = z.object({
  /** Soonest first. */
  upcoming: z.array(cinemaTripSchema),
  /** Past and cancelled, most recent first. */
  past: z.array(cinemaTripSchema),
})
/** AE6 (#355): asked for a matched film, each person's latest watch of it ("Seen · 12 Mar 2024").
 *  `seenKnown` false (a listing, an event, no film) means the list says nothing either way. */
export const invitablePersonSchema = tripPersonSchema.extend({ lastWatchedOn: cinemaDateSchema.nullable().default(null) })
export const invitablePeopleSchema = z.object({ people: z.array(invitablePersonSchema), seenKnown: z.boolean().default(false) })

export type CinemaTrip = z.infer<typeof cinemaTripSchema>
export type CinemaTripList = z.infer<typeof cinemaTripListSchema>
export type CinemaTripInvitee = CinemaTrip['invitees'][number]
export type CinemaTripTicket = CinemaTrip['tickets'][number]
export type TripReply = z.infer<typeof tripReplySchema>
export type TripPerson = z.infer<typeof tripPersonSchema>
export type InvitablePeople = z.infer<typeof invitablePeopleSchema>
export type InvitablePerson = z.infer<typeof invitablePersonSchema>

// AE9 (#355): a page for each person. Read-only, and nothing from Settings: no PIN, session,
// notification setting or connected account.
const personDateSchema = z.string().regex(/^\d{4}-\d{2}-\d{2}$/)
export const personPageSchema = z.object({
  profileId: z.string().uuid(),
  displayName: z.string().min(1),
  /** The reader's own page: the web opens You instead. */
  isYou: z.boolean(),
  /** Different films watched this calendar year (London), and ever. */
  watchedThisYear: z.number().int().nonnegative(),
  watchedTotal: z.number().int().nonnegative(),
  /** The last ten diary entries, newest first. */
  diary: z.array(z.object({
    movieId: z.string().uuid(),
    title: z.string().min(1),
    year: z.number().int().nullable(),
    posterPath: z.string().nullable(),
    watchedOn: personDateSchema,
    rating: z.number().min(0.5).max(5).nullable(),
    rewatch: z.boolean(),
  })),
  /** The last ten copies they added that are still on the shelves, newest first. */
  recentlyAdded: z.array(z.object({
    copyId: z.string().uuid(),
    movieId: z.string().uuid(),
    title: z.string().min(1),
    posterPath: z.string().nullable(),
    formats: z.array(z.string()),
    addedOn: personDateSchema,
  })),
  /** Their wants, newest first, the first twenty, and how many in all. */
  wants: z.array(z.object({
    movieId: z.string().uuid(),
    title: z.string().min(1),
    year: z.number().int().nullable(),
    posterPath: z.string().nullable(),
  })),
  wantsTotal: z.number().int().nonnegative(),
  /** Discs they have, or have asked for, now. */
  loans: z.array(z.object({
    loanId: z.string().uuid(),
    movieId: z.string().uuid(),
    title: z.string().min(1),
    posterPath: z.string().nullable(),
    state: z.enum(['asked_for', 'out']),
    lentDate: personDateSchema.nullable(),
    dueDate: personDateSchema.nullable(),
    neededBy: personDateSchema.nullable(),
  })),
})
export type PersonPage = z.infer<typeof personPageSchema>

