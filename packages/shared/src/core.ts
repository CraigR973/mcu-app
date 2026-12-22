/**
 * The schemas the web app's shell reads before any page has loaded: sign-in, the profile, the
 * sidebar, search, the offline queue's disc writes and the push check (22 Dec, #436).
 *
 * **Imported by the shell as `@mcu/shared/core`, never through the package's index.** The index
 * (`schemas.ts`) holds every other screen's schemas, and whatever the shell imports lands in the
 * web's entry chunk, which has a budget (#393). Pages read these through the index as before:
 * `schemas.ts` re-exports this module. A schema moves here only when the shell needs it.
 */
import { z } from 'zod'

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

export type UserRole = z.infer<typeof userRoleSchema>

export type TokenPair = z.infer<typeof tokenPairSchema>

export type ProfileResponse = z.infer<typeof profileResponseSchema>

export type MovieListItem = z.infer<typeof movieListItemSchema>

export type CollectionCopy = z.infer<typeof collectionCopySchema>

export type EditionSource = z.infer<typeof editionSourceSchema>

export type SearchResponse = z.infer<typeof searchResponseSchema>

export type MovieLocation = z.infer<typeof locationSchema>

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

export type CollectionItem = z.infer<typeof collectionItemSchema>

export type ExistingCopy = z.infer<typeof existingCopySchema>

export type DuplicateCheck = z.infer<typeof duplicateCheckSchema>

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

export type SmartCollectionIcon = z.infer<typeof smartCollectionIconSchema>

export type CollectionSort = z.infer<typeof collectionSortSchema>

export type CollectionSortOrder = z.infer<typeof collectionSortOrderSchema>

export type SmartCollectionFilters = z.infer<typeof smartCollectionFiltersSchema>

export type SmartCollection = z.infer<typeof smartCollectionSchema>

export type SmartCollectionList = z.infer<typeof smartCollectionListSchema>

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

export type BeyondResult = z.infer<typeof beyondResultSchema>

export type BeyondSearchResponse = z.infer<typeof beyondSearchResponseSchema>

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

export type VapidKey = z.infer<typeof vapidKeySchema>

export type PushSubscriptionRecord = z.infer<typeof pushSubscriptionSchema>

export type PushSubscriptionList = z.infer<typeof pushSubscriptionListSchema>

export type PushDeviceStatus = z.infer<typeof pushDeviceStatusSchema>

export type ValueBasis = z.infer<typeof valueBasisSchema>

export type CopyValuation = z.infer<typeof copyValuationSchema>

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
