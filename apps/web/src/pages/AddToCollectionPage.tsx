import { useEffect, useRef, useState } from 'react'
import { useMutation, useQuery, useQueryClient, type UseQueryResult } from '@tanstack/react-query'
import { Camera, Check, ChevronRight, Loader2, Plus, Search } from 'lucide-react'
import { Link, useNavigate, useSearchParams } from 'react-router'

import BarcodeLookupPanel, { type BarcodeHint } from '@/components/collection/BarcodeLookupPanel'
import CopyForm, { EMPTY_COPY, FORMATS_FIELD_ID } from '@/components/collection/CopyForm'
import DuplicatePrompt from '@/components/collection/DuplicatePrompt'
import MaybeOwnedNotice from '@/components/collection/MaybeOwnedNotice'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { PageHeader } from '@/components/ui/page-header'
import { Badge } from '@/components/ui/badge'
import { Poster } from '@/components/movies/Poster'
import {
  checkDuplicate,
  confirmBarcode,
  DuplicateItemError,
  fetchFacets,
  fetchMovie,
  formatLabel,
  searchTmdb,
  shelfLabel,
  type FilmReference,
  type BarcodeCandidate,
  type CollectionFacets,
  type CollectionItemFields,
  type DuplicateCheck,
  type DuplicateReason,
  type MovieDetail,
  type TmdbSearchResult,
} from '@/lib/api'
import { formatsFromParams } from '@/lib/copy-formats'
import { listState, queryErrorMessage } from '@/lib/query-state'
import { addOrQueue } from '@/lib/sync'

/** The film this disc is a copy of, however it was found. */
interface ChosenFilm {
  title: string
  year: number | null
  posterPath: string | null
  /** Set when the catalogue already has the film; otherwise the TMDB id creates it. */
  movieId: string | null
  tmdbId: number | null
  /** Batch Y5: a TMDB series the catalogue does not have yet, by its own id. */
  tmdbTvId: number | null
  /** Batch Y5: a disc TMDB does not have, added by its title and kept off "Still to identify". */
  byTitle: boolean
}

/** AI4 (#406): the disc just added, said at the top of the page that stays for the next. */
interface Added {
  title: string
  movieId: string | null
  queued: boolean
  what: string
}

/** AI4: where a ticked format or a chosen place came from, for the line under it. */
type Origin = 'listing' | 'owned' | 'last' | null

function resultKey(result: TmdbSearchResult): string {
  return `${result.mediaType ?? 'film'}-${String(result.tmdbId)}`
}

function chosenFrom(result: TmdbSearchResult): ChosenFilm {
  const series = result.mediaType === 'tv'
  return {
    title: result.title,
    year: result.year,
    posterPath: result.posterPath,
    // Attaching to the existing row rather than the TMDB id when we already have the
    // film: `movies.tmdb_id` is unique, and two rows would split one film's discs.
    movieId: result.movieId,
    tmdbId: result.movieId || series ? null : result.tmdbId,
    tmdbTvId: result.movieId || !series ? null : result.tmdbId,
    byTitle: false,
  }
}

function chosenFromBarcode(candidate: BarcodeCandidate): ChosenFilm {
  return {
    title: candidate.title,
    year: candidate.year,
    posterPath: candidate.posterPath,
    movieId: candidate.movieId,
    tmdbId: candidate.movieId ? null : candidate.tmdbId,
    tmdbTvId: null,
    byTitle: false,
  }
}

function chosenByTitle(title: string): ChosenFilm {
  return { title, year: null, posterPath: null, movieId: null, tmdbId: null, tmdbTvId: null, byTitle: true }
}

/** AE1: the film an address names, already in the catalogue. */
function chosenFromMovie(movie: MovieDetail): ChosenFilm {
  return {
    title: movie.title,
    year: movie.year,
    posterPath: movie.posterPath,
    movieId: movie.id,
    tmdbId: null,
    tmdbTvId: null,
    byTitle: false,
  }
}

/** "Front · 2nd shelf", "Garage · top row" or the typed place; null when none is chosen. */
function placePhrase(fields: CollectionItemFields, facets: CollectionFacets | undefined): string | null {
  if (!fields.section) return fields.location ?? null
  const shelf = facets?.sections
    .find((entry) => entry.section === fields.section)
    ?.shelves.find((entry) => entry.shelf === fields.shelf)
  const within = shelf ? shelfLabel(shelf) : fields.shelf ? `${fields.shelf} shelf` : (fields.location ?? null)
  return within ? `${fields.section} · ${within}` : fields.section
}

function formatsPhrase(formats: string[]): string {
  return formats.map((code) => formatLabel(code) ?? code).join(' + ')
}

const FORMAT_NOTES: Record<Exclude<Origin, null>, string> = {
  listing: 'Ticked from the shop listings. Tick two only for a combo pack.',
  owned: 'Ticked as the copy you own. Tick two only for a combo pack.',
  last: 'As your last disc. Tick two only for a combo pack.',
}

export default function AddToCollectionPage() {
  const navigate = useNavigate()
  const queryClient = useQueryClient()

  // AI4 (#406): one screen finds the film, by scan or by title, with no tabs. Searching by
  // title puts the results where the scan button was; "Scan instead" brings it back.
  const [searching, setSearching] = useState(false)
  // AE1 (#356): "Scan its barcode" on a film named by the address opens the camera at once.
  const [scanNow, setScanNow] = useState(false)
  const [scannedBarcode, setScannedBarcode] = useState<string | null>(null)
  // What the scan said about the box besides its film: the formats the form ticks.
  const [barcodeHint, setBarcodeHint] = useState<BarcodeHint | null>(null)
  const [query, setQuery] = useState('')
  const [submitted, setSubmitted] = useState('')
  // AE1 (#355): "A separate copy" on a copy's edit form opens this page for the same film with
  // the new format chosen, and a film's own "Add a copy" names its film. The address is the
  // starting point only; "Change" leaves it behind.
  const [searchParams] = useSearchParams()
  const presetMovieId = searchParams.get('movie')
  const [presetDismissed, setPresetDismissed] = useState(false)
  const presetActive = presetMovieId !== null && !presetDismissed
  // The film page's own key and reader, so a film just viewed is already in hand, offline too.
  const presetQuery = useQuery({
    queryKey: ['movie', presetMovieId],
    queryFn: () => fetchMovie(presetMovieId ?? ''),
    enabled: presetActive,
  })
  const [chosen, setChosen] = useState<ChosenFilm | null>(null)
  const film = chosen ?? (presetActive && presetQuery.data ? chosenFromMovie(presetQuery.data) : null)
  // AE1: a new copy starts with no format, unless the address names the one to add.
  const [fields, setFields] = useState<CollectionItemFields>(() => ({
    ...EMPTY_COPY,
    formats: formatsFromParams(searchParams.getAll('format')),
  }))
  const [formatFrom, setFormatFrom] = useState<Origin>(null)
  const [placeFrom, setPlaceFrom] = useState<Origin>(null)
  // AE1: a save was tried with no format, so the form says what is missing.
  const [formatsMissing, setFormatsMissing] = useState(false)
  // The 409's own answer, for a save that skipped or outran the check below.
  const [conflict, setConflict] = useState<DuplicateCheck | null>(null)
  // #408: the duplicate prompt's answer, held for Add. A separate copy until another is given.
  const [duplicateChoice, setDuplicateChoice] = useState<DuplicateReason>('another_copy')
  // AI4: the page stays after Add, saying what was added, with the visit's list below.
  const [added, setAdded] = useState<Added | null>(null)
  const [visit, setVisit] = useState<string[]>([])

  const facetsQuery = useQuery({ queryKey: ['facets'], queryFn: fetchFacets })
  const place = placePhrase(fields, facetsQuery.data)

  const searchQuery = useQuery({
    queryKey: ['tmdb-search', submitted],
    queryFn: () => searchTmdb(submitted),
    enabled: submitted.length >= 2,
  })

  function filmRef(chosen: ChosenFilm): FilmReference {
    if (chosen.movieId) return { movieId: chosen.movieId }
    if (chosen.tmdbTvId !== null) return { tmdbTvId: chosen.tmdbTvId }
    if (chosen.byTitle) return { title: chosen.title }
    return { tmdbId: chosen.tmdbId ?? 0 }
  }

  // §3.1 wants the warning *before* saving, so the check asks as soon as the film is known
  // rather than letting the save be rejected; the POST enforces it independently. Since AE1 it
  // asks again whenever the formats change: whether a 4K is an upgrade depends on the format
  // chosen, and a new copy starts with none. Batch X10 (#280): the barcode and the title go
  // too, so a box already on a shelf and an unidentified twin are named, neither of which the
  // film's id can see. A failed check does not block the add: the server's 409 still holds.
  const filmKey = film ? filmRef(film) : null
  const check = useQuery({
    queryKey: ['duplicate-check', filmKey, fields.formats, scannedBarcode, film?.title ?? null, film?.year ?? null],
    queryFn: () => {
      if (!film) throw new Error('Choose a film first')
      return checkDuplicate(filmRef(film), fields.formats, { barcode: scannedBarcode, title: film.title, year: film.year })
    },
    enabled: film !== null,
    retry: false,
    staleTime: 0,
    // The last answer stays while a new format is asked about, so the prompt does not blink;
    // never an answer about a different film.
    placeholderData: (previous, previousQuery) =>
      JSON.stringify(previousQuery?.queryKey[1] ?? null) === JSON.stringify(filmKey) ? previous : undefined,
  })
  const duplicate = conflict ?? (check.data?.isDuplicate ? check.data : null)
  // What Add confirms a duplicate as. An upgrade only while the check still says it is one: a
  // format changed to one that is not drops the answer rather than send a wrong one.
  const duplicateReason: DuplicateReason | undefined = duplicate
    ? duplicate.isUpgrade && duplicateChoice === 'upgrade'
      ? 'upgrade'
      : 'another_copy'
    : undefined
  // Batch X10: an unidentified owned film this may be. A warning, never a reason to refuse.
  const maybeOwned = check.data?.maybeOwned ?? null

  function chooseFilm(next: ChosenFilm, hint: BarcodeHint | null = barcodeHint) {
    setChosen(next)
    setConflict(null)
    setDuplicateChoice('another_copy')
    // AI4: the box in hand says its format, which beats the last disc's.
    if (hint && hint.formats.length > 0) {
      setFields((current) => ({ ...current, formats: hint.formats }))
      setFormatFrom(hint.owned ? 'owned' : 'listing')
    }
  }

  /** Forget the chosen film, the one the address named included. */
  function clearFilm() {
    setChosen(null)
    setPresetDismissed(true)
    setConflict(null)
    setDuplicateChoice('another_copy')
  }

  /** "Change": back to the finding. A scan's barcode goes with its film, unless the person is
   *  finding that barcode's film by title, which the page says above the results. */
  function changeFilm() {
    clearFilm()
    if (!searching) {
      setScannedBarcode(null)
      setBarcodeHint(null)
    }
  }

  /** The panel waits on this; the duplicate check now follows the choice by itself. */
  function chooseBarcode(candidate: BarcodeCandidate, barcode: string, hint: BarcodeHint): Promise<void> {
    setScannedBarcode(barcode)
    setBarcodeHint(hint)
    chooseFilm(chosenFromBarcode(candidate), hint)
    return Promise.resolve()
  }

  const manualChoice = useMutation({
    mutationFn: async ({ result, barcode }: { result: TmdbSearchResult; barcode: string }) => {
      const chosen = chosenFrom(result)
      await confirmBarcode({
        barcode,
        title: chosen.title,
        source: 'manual',
        movieId: chosen.movieId,
        tmdbId: chosen.tmdbId,
      })
      return chosen
    },
    onSuccess: (picked, { barcode }) => {
      setScannedBarcode(barcode)
      chooseFilm(picked)
    },
  })

  function chooseTitle(result: TmdbSearchResult) {
    // Batch Y5: the barcode cache knows films only, so a series skips the confirmation; the
    // barcode still goes on the copy, where the next scan finds it as an owned disc.
    if (scannedBarcode && result.mediaType !== 'tv') {
      manualChoice.mutate({ result, barcode: scannedBarcode })
      return
    }
    chooseFilm(chosenFrom(result))
  }

  function changeFields(next: CollectionItemFields) {
    if (next.formats !== fields.formats) setFormatFrom(null)
    if (next.section !== fields.section || next.shelf !== fields.shelf || next.location !== fields.location) setPlaceFrom(null)
    setFields(next)
  }

  /** "Scan instead": the search and any barcode being found by title are set down. */
  function scanInstead() {
    setSearching(false)
    setSubmitted('')
    setScannedBarcode(null)
    setBarcodeHint(null)
    setScanNow(false)
    manualChoice.reset()
  }

  // The film's local id at the moment the mutation is defined, so `onSuccess` does not
  // have to narrow a nullable piece of state it cannot prove is still set.
  const chosenMovieId = film?.movieId ?? null

  const addAttempt = useRef<{ body: string; id: string } | null>(null)

  /** AI4: the disc is in, and the page is ready for the next one, keeping format and place. */
  function readyForNext(title: string, movieId: string | null, queued: boolean) {
    const what = [formatsPhrase(fields.formats), place].filter(Boolean).join(' · ')
    setAdded({ title, movieId, queued, what })
    setVisit((titles) => [...titles, title])
    setFields((current) => ({
      ...EMPTY_COPY,
      formats: current.formats,
      section: current.section,
      shelf: current.shelf,
      location: current.location,
    }))
    setFormatFrom(fields.formats.length > 0 ? 'last' : null)
    setPlaceFrom(place ? 'last' : null)
    setFormatsMissing(false)
    clearFilm()
    setScannedBarcode(null)
    setBarcodeHint(null)
    setSearching(false)
    setScanNow(false)
    setQuery('')
    setSubmitted('')
    manualChoice.reset()
    addAttempt.current = null
  }

  const add = useMutation({
    mutationFn: (confirmDuplicate?: DuplicateReason) => {
      if (!film) throw new Error('Choose a film first')
      const input = {
        ...fields,
        ...filmRef(film),
        ...(scannedBarcode ? { barcode: scannedBarcode } : {}),
        confirmDuplicate,
      }
      const body = JSON.stringify(input)
      if (addAttempt.current?.body !== body) addAttempt.current = { body, id: crypto.randomUUID() }
      return addOrQueue({ ...input, clientRequestId: addAttempt.current.id })
    },
    onSuccess: ({ item, queued }, confirmDuplicate) => {
      void queryClient.invalidateQueries({ queryKey: ['movies'] })
      void queryClient.invalidateQueries({ queryKey: ['search'] })
      void queryClient.invalidateQueries({ queryKey: ['facets'] })
      const title = film?.title ?? 'The disc'
      if (item !== null) {
        void queryClient.invalidateQueries({ queryKey: ['movie-copies', item.movieId] })
        // The film's own record carries its copy count and best format, and since AE1 this
        // page reads it too: a copy just added must not leave the film saying one fewer.
        void queryClient.invalidateQueries({ queryKey: ['movie', item.movieId] })
        // §4.2's upgrade goes on to the film's page, where the old disc is listed for sale. The
        // answer is read from the save itself, so it is the one this disc went in with.
        if (confirmDuplicate === 'upgrade') {
          navigate(`/movies/${item.movieId}?upgraded=1`)
          return
        }
        readyForNext(title, item.movieId, false)
        return
      }
      // Queued. A film added by TMDB id has no local row yet, so there is no page to open
      // until it syncs; the banner is where this disc lives meanwhile.
      const known = chosenMovieId
      if (known !== null) {
        void queryClient.invalidateQueries({ queryKey: ['movie-copies', known] })
        void queryClient.invalidateQueries({ queryKey: ['movie', known] })
      }
      readyForNext(title, known, queued)
    },
    onError: (error) => {
      // The 409 is not a failure to report — it is §3.5's prompt arriving the other way
      // round, for a save that skipped or outran the preflight check.
      if (error instanceof DuplicateItemError) {
        addAttempt.current = null
        setConflict(error.duplicate)
      }
    },
  })

  const results = searchQuery.data?.results ?? []
  const series = searchQuery.data?.series ?? []
  const searchState = listState(searchQuery, results.length === 0 && series.length === 0)
  const searchedFor = searchQuery.data?.query ?? submitted
  const seriesHeading = useRef<HTMLParagraphElement>(null)
  const searched = searching && submitted.length >= 2
  // A scan being looked up or confirmed has the screen to itself, as the mock-up's "Is this
  // the disc?" does; "Scan again" or "search by title" ends it.
  const resolvingScan = scannedBarcode !== null && !searching
  const presetLoading = presetActive && !presetQuery.data && !presetQuery.isError

  function save() {
    if (fields.formats.length === 0) {
      setFormatsMissing(true)
      document.getElementById(FORMATS_FIELD_ID)?.scrollIntoView?.({ block: 'center' })
      return
    }
    add.mutate(duplicateReason)
  }

  const nextStarts = [formatsPhrase(fields.formats), place].filter(Boolean).join(', ')

  return (
    <div className="page-shell-narrow space-y-6">
      <PageHeader backTo="/movies" backLabel="Back to the archive" eyebrow="Catalogue entry" title="Add a disc" description="Scan the box or find the film, then say its format and where it lives." />

      {film === null && added && <AddedNote key={visit.length} added={added} />}

      {film === null && (presetLoading || presetQuery.isError) && presetActive ? (
        <PresetFilm query={presetQuery} onFindAnother={clearFilm} />
      ) : null}

      {film === null && !presetLoading && (
        <section className="space-y-4" aria-labelledby="choose-film-heading">
          <h2 id="choose-film-heading" className={resolvingScan ? 'sr-only' : 'section-heading'}>
            {added ? 'Next disc?' : 'Which film?'}
          </h2>

          {!searching && (
            <BarcodeLookupPanel
              scanLabel={added ? 'Scan the next disc' : 'Scan the barcode'}
              startCamera={scanNow}
              onBarcodeChange={(barcode) => {
                // A newly read physical product invalidates any earlier candidate.
                // Keeping the old film selected here would let its save button attach
                // the new barcode to the wrong movie while lookup was still pending.
                setScannedBarcode(barcode)
                setBarcodeHint(null)
                clearFilm()
              }}
              onConfirmed={chooseBarcode}
              onManualSearch={(barcode, hint) => {
                setScannedBarcode(barcode)
                setBarcodeHint(hint)
                clearFilm()
                setSearching(true)
              }}
            />
          )}

          {searching && (
            <Button type="button" variant="ghost" className="-ml-3 text-primary" onClick={scanInstead}>
              <Camera className="h-4 w-4" />
              Scan instead
            </Button>
          )}

          {searching && scannedBarcode && (
            <div className="rounded-lg border border-border bg-muted/30 p-3 text-sm">
              <p className="font-medium text-foreground">Finding barcode {scannedBarcode} by title</p>
              <p className="mt-1 text-muted-foreground">
                Choose the film below. It is still matched to this barcode before the disc is added.
              </p>
            </div>
          )}

          {!resolvingScan && (
            <>
              {!searching && (
                <div className="flex items-center gap-3 text-xs text-muted-foreground" aria-hidden>
                  <span className="h-px flex-1 bg-border" />
                  or
                  <span className="h-px flex-1 bg-border" />
                </div>
              )}
              <form
                className="space-y-1.5"
                onSubmit={(event) => {
                  event.preventDefault()
                  setSubmitted(query.trim())
                  setSearching(true)
                }}
              >
                <label htmlFor="title-search" className="block text-xs font-medium text-muted-foreground">
                  Search by title
                </label>
                <div className="flex gap-2">
                  <Input
                    id="title-search"
                    type="search"
                    className="h-12"
                    value={query}
                    onChange={(event) => setQuery(event.target.value)}
                    placeholder="Title, and year if known"
                  />
                  <Button type="submit" size="icon" className="h-12 w-12 shrink-0" variant={searched ? 'default' : 'secondary'} aria-label="Search" disabled={query.trim().length < 2}>
                    {searchQuery.isFetching ? <Loader2 className="h-4 w-4 animate-spin" /> : <Search className="h-4 w-4" />}
                  </Button>
                </div>
                {!searching && (
                  <p className="text-xs text-muted-foreground">Not on TMDB? Search anyway: the last result adds it by its title.</p>
                )}
              </form>
            </>
          )}

          {searched && searchState === 'error' && (
            <p role="alert" className="text-sm text-destructive">
              {queryErrorMessage(searchQuery.error, 'Could not reach TMDB.')}
            </p>
          )}

          {searched && searchState === 'offline' && (
            <p className="text-sm text-muted-foreground">Waiting for the network — TMDB has not answered yet.</p>
          )}

          {/* Only once results genuinely arrived: a paused query has no results either,
              and "no films matched" would be a confident lie about a search that never ran. */}
          {searched && searchState === 'empty' && (
            <p className="text-sm text-muted-foreground">No films or series matched “{submitted}”.</p>
          )}

          {searched && results.length > 0 && (
            <div className="flex flex-wrap items-baseline justify-between gap-2">
              <p className="page-kicker">Films</p>
              {/* The series follow up to twenty films; on a phone that is a long way down. */}
              {series.length > 0 && (
                <button
                  type="button"
                  className="text-xs font-semibold text-primary underline-offset-2 hover:underline"
                  onClick={() => seriesHeading.current?.scrollIntoView({ behavior: 'smooth', block: 'start' })}
                >
                  {series.length === 1 ? '1 TV series' : `${String(series.length)} TV series`}, below ↓
                </button>
              )}
            </div>
          )}
          {searched && (
            <ul className="space-y-2" aria-label="Films found">
              {results.map((result) => (
                <li key={resultKey(result)}>
                  <ResultButton
                    result={result}
                    disabled={manualChoice.isPending}
                    pending={manualChoice.isPending && manualChoice.variables?.result === result}
                    onChoose={() => chooseTitle(result)}
                  />
                </li>
              ))}
            </ul>
          )}

          {/* Batch Y5 (#277): TMDB's series for the same words, apart from the films. */}
          {searched && series.length > 0 && (
            <>
              <p ref={seriesHeading} className="page-kicker scroll-mt-20">TV series</p>
              <ul className="space-y-2" aria-label="TV series found">
                {series.map((result) => (
                  <li key={resultKey(result)}>
                    <ResultButton result={result} disabled={manualChoice.isPending} pending={false} onChoose={() => chooseTitle(result)} />
                  </li>
                ))}
              </ul>
            </>
          )}

          {/* Batch Y5: a disc TMDB does not have (John Krish's "A Day in the Life", 16 Oct).
              AI4: the last result, as the search hint says, rather than a box of its own. */}
          {searched && (searchState === 'ready' || searchState === 'empty') && (
            <button
              type="button"
              onClick={() => chooseFilm(chosenByTitle(searchedFor))}
              aria-describedby="title-add-note"
              className="flex min-h-16 w-full items-center gap-3 rounded-xl border border-dashed border-input p-3 text-left hover:bg-muted/50"
            >
              <span className="flex h-11 w-11 shrink-0 items-center justify-center rounded-full bg-muted" aria-hidden>
                <Plus className="h-5 w-5" />
              </span>
              <span className="min-w-0 flex-1">
                {/* Two lines before a long title is cut, so "by its title" is still read. */}
                <span className="line-clamp-2 break-words font-semibold text-foreground">Add “{searchedFor}” by its title</span>
                <span id="title-add-note" aria-hidden className="block text-xs text-muted-foreground">
                  For a disc TMDB doesn’t have. It gets no poster or cast.
                </span>
              </span>
            </button>
          )}

          {manualChoice.isError && (
            <p role="alert" className="text-sm text-destructive">
              {queryErrorMessage(manualChoice.error, 'That barcode match could not be confirmed.')}
            </p>
          )}

          {added && !searching && !resolvingScan && (
            <div className="space-y-2 text-sm text-muted-foreground">
              {nextStarts && (
                <p className="rounded-lg border border-border bg-card px-3.5 py-3">
                  The next disc starts as <span className="font-semibold text-foreground">{nextStarts}</span>. Change
                  either after you scan.
                </p>
              )}
              <p>This visit: {visit.join(', ')}.</p>
            </div>
          )}
        </section>
      )}

      {film && (
        <>
          <section aria-label="The film" className="flex items-center gap-3 rounded-xl border border-border bg-card p-2">
            <Poster path={film.posterPath} title={film.title} size="w92" decorative className="h-[60px] w-10 shrink-0 rounded-sm" />
            <p className="min-w-0 flex-1">
              <span className="block truncate font-semibold text-foreground">{film.title}</span>
              <span className="block text-xs text-muted-foreground">
                {[film.year ? String(film.year) : null, scannedBarcode ? 'barcode saved' : null, !chosen ? 'A new copy of this film.' : null]
                  .filter((piece): piece is string => piece !== null)
                  .map((piece, index) => (
                    <span key={piece}>
                      {index > 0 ? ' · ' : null}
                      <span>{piece}</span>
                    </span>
                  ))}
              </span>
            </p>
            {/* AE1 (#356): from a film's own "Add a copy", the box's barcode can still go on
                the copy: the scan finds the film again, with the barcode. */}
            {!chosen && !scannedBarcode && (
              <Button
                type="button"
                variant="ghost"
                size="sm"
                className="h-11 px-2 text-primary"
                onClick={() => {
                  changeFilm()
                  setScanNow(true)
                }}
              >
                Scan its barcode
              </Button>
            )}
            <Button type="button" variant="ghost" size="sm" className="h-11 px-2 text-primary" onClick={changeFilm}>
              Change
            </Button>
          </section>

          {maybeOwned && <MaybeOwnedNotice film={maybeOwned} />}

          {duplicate && (
            <DuplicatePrompt
              duplicate={duplicate}
              choice={duplicateChoice}
              onChoose={setDuplicateChoice}
              pending={add.isPending}
              onCancel={changeFilm}
            />
          )}

          <section aria-label="This disc">
            <CopyForm
              value={fields}
              onChange={changeFields}
              disabled={add.isPending}
              formatsMissing={formatsMissing}
              formatNote={formatFrom ? FORMAT_NOTES[formatFrom] : null}
              placeNote={placeFrom === 'last' ? 'Same place as your last disc.' : place ? 'Kept for the next disc too.' : ''}
            />
          </section>

          {add.isError && !(add.error instanceof DuplicateItemError) && (
            <p role="alert" className="text-sm text-destructive">
              {queryErrorMessage(add.error, 'Could not save that disc.')}
            </p>
          )}

          <div className="sticky bottom-0 -mx-4 border-t border-border bg-background/95 px-4 py-3 backdrop-blur sm:static sm:mx-0 sm:border-0 sm:bg-transparent sm:p-0">
            <Button type="button" className="h-12 w-full min-w-0 sm:w-auto" disabled={add.isPending} onClick={save}>
              {add.isPending ? <Loader2 className="h-4 w-4 animate-spin" /> : <Plus className="h-4 w-4" />}
              <span className="truncate">{place ? `Add to ${place}` : 'Add this disc'}</span>
            </Button>
          </div>
        </>
      )}
    </div>
  )
}

/** AI4: what the last Add did, with the way to its film. */
function AddedNote({ added }: { added: Added }) {
  const note = useRef<HTMLDivElement>(null)
  // The Add button was at the foot of the form; the next disc starts at the top.
  useEffect(() => {
    note.current?.scrollIntoView?.({ block: 'start' })
  }, [])
  return (
    <div ref={note} role="status" className="flex scroll-mt-24 items-center gap-3 rounded-xl border border-success/50 bg-success/10 px-3.5 py-3">
      <Check className="h-5 w-5 shrink-0 text-success" aria-hidden />
      <div className="min-w-0 flex-1">
        <p className="truncate text-sm font-semibold text-foreground">
          {added.queued ? `Saved ${added.title} on this phone` : `Added ${added.title}`}
        </p>
        <p className="text-xs text-muted-foreground">
          {added.queued ? 'It goes up when you are back online.' : added.what}
        </p>
      </div>
      {added.movieId && (
        <Link to={`/movies/${added.movieId}`} className="inline-flex min-h-11 shrink-0 items-center text-sm font-semibold text-primary">
          Open film
        </Link>
      )}
    </div>
  )
}

function ResultButton({
  result,
  disabled,
  pending,
  onChoose,
}: {
  result: TmdbSearchResult
  disabled: boolean
  pending: boolean
  onChoose: () => void
}) {
  return (
    <button
      type="button"
      onClick={onChoose}
      disabled={disabled}
      className="flex min-h-20 w-full items-center gap-3 rounded-xl border border-border bg-card p-2.5 text-left transition-colors hover:bg-muted/50 disabled:opacity-50"
    >
      <Poster path={result.posterPath} title={result.title} size="w92" decorative className="h-[72px] w-12 shrink-0 rounded-sm" />
      <span className="min-w-0 flex-1">
        <span className="flex flex-wrap items-center gap-x-2 gap-y-1">
          <span className="font-semibold text-foreground">{result.title}</span>
          {result.year && <span className="text-xs text-muted-foreground">{result.year}</span>}
          {result.mediaType === 'tv' && <Badge>TV series</Badge>}
          {result.inCollection && <Badge tone="success">Already catalogued</Badge>}
        </span>
        {/* Batch Y5: no `block` here, which overrode the clamp and printed a whole overview. */}
        <span className="mt-0.5 line-clamp-2 text-xs text-muted-foreground">{result.overview}</span>
      </span>
      {pending ? (
        <Loader2 className="h-4 w-4 shrink-0 animate-spin text-primary" />
      ) : (
        <ChevronRight className="h-4 w-4 shrink-0 text-muted-foreground" aria-hidden />
      )}
    </button>
  )
}

/** AE1: the film the address named, while it loads or when it cannot. */
function PresetFilm({ query, onFindAnother }: { query: UseQueryResult<MovieDetail>; onFindAnother: () => void }) {
  if (query.isError) {
    return (
      <div className="space-y-2 rounded-lg border border-border p-3 text-sm">
        <p role="alert" className="text-destructive">{queryErrorMessage(query.error, 'That film could not be loaded.')}</p>
        <Button type="button" variant="outline" size="sm" onClick={onFindAnother}>
          Find it below instead
        </Button>
      </div>
    )
  }
  return (
    <p role="status" className="flex items-center gap-2 text-sm text-muted-foreground">
      <Loader2 className="h-4 w-4 animate-spin" aria-hidden /> Finding the film…
    </p>
  )
}
