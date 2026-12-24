import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import type { AssignedReview, ReviewAnswer } from '@mcu/shared'
import { useEffect, useRef, useState } from 'react'
import { Link, useSearchParams } from 'react-router'

import { NeedsYouList } from '@/components/dashboard/NeedsYouList'
import { Button } from '@/components/ui/button'
import { PageHeader } from '@/components/ui/page-header'
import { StatePanel } from '@/components/ui/state-panel'
import { useAuth } from '@/context/auth'
import { answerReview, closeReview, fetchAssignedReviews, fetchAttention, fetchNeedsYou, reopenReview } from '@/lib/api'
import { attentionRows } from '@/lib/attention'
import { useDidYouWatch } from '@/lib/did-you-watch'
import { byWhose, needsYouRows } from '@/lib/needs-you'
import { useNightInvites } from '@/lib/night-invites'
import { listState, queryErrorMessage } from '@/lib/query-state'
import { formatDayMonth } from '@/lib/utils'

const STATUS = {
  open: 'Needs your observation',
  answered: 'Answered — awaiting correction',
  changed: 'The record changed — needs another look',
  resolved: 'Resolved through the catalogue',
  closed: 'Closed',
}

/** AI3 (#406): a doubtful Letterboxd diary line, asked of its own person only. */
const isDiary = (review: AssignedReview) => review.kind === 'diary_entry' || review.kind === 'diary_correction'
const isDone = (review: AssignedReview) => review.status === 'resolved' || review.status === 'closed'

/** AI3 (#406): what a diary question's tap did. It is never the admin's move: a film records the
 *  watch or moves it, "None of these" records nothing, and one settled another way is done too. */
function diaryStatus(review: AssignedReview): string {
  const entry = review.kind === 'diary_entry'
  if (review.status !== 'resolved') return 'Needs your answer'
  if (review.answer === 'none') return entry ? 'Done — nothing recorded' : 'Done — the watch stays where it was'
  if (review.answer && review.answer !== 'unsure') return entry ? 'Done — the watch is recorded' : 'Done — the watch moved'
  return entry ? 'Done — the watch was recorded meanwhile' : 'Done — the watch changed meanwhile'
}

/** AG11 (#390): a want's question resolves once Wanted names the film its answer names, whether
 *  the want was corrected or already was, so its words claim no catalogue work. AH2 (#401): a
 *  closed question says who closed it, and when. */
function statusLabel(review: AssignedReview): string {
  if (review.status === 'resolved' && review.kind === 'wanted_identity') return 'Resolved — the want is the film the answer names'
  if (review.status === 'closed') {
    const by = review.closedByName ? ` by ${review.closedByName}` : ''
    const when = review.closedAt ? ` · ${formatDayMonth(review.closedAt)}` : ''
    return `Closed${by}${when}`
  }
  if (isDiary(review)) return diaryStatus(review)
  return STATUS[review.status]
}

/** AI3 (#406): one tap answers a diary question, with no Save step. A film records the watch, or
 *  moves it for a correction; "None of these" records nothing; "Not sure yet" leaves it open. */
function DiaryChoices({ review }: { review: AssignedReview }) {
  const client = useQueryClient()
  const tap = useMutation({
    mutationFn: (answer: ReviewAnswer) => answerReview(review.id, review.revision, answer),
    onSuccess: async () => {
      await Promise.all(['assigned-reviews', 'needs-you', 'watch-log', 'movie'].map(key => client.invalidateQueries({ queryKey: [key] })))
    },
  })
  return (
    <div className="space-y-2">
      <div role="group" aria-label="Your answer" className="grid gap-2">
        {review.choices.map(option => (
          <Button key={option.value} type="button" disabled={tap.isPending} onClick={() => tap.mutate(option.value)}
            variant={option.value === 'none' ? 'secondary' : option.value === 'unsure' ? 'ghost' : 'outline'}
            className="h-auto min-h-11 w-full justify-start whitespace-normal py-2 text-left">
            {tap.isPending && tap.variables === option.value ? 'Saving…' : option.label}
          </Button>
        ))}
      </div>
      {tap.isError ? <p role="alert" className="text-sm text-destructive">{queryErrorMessage(tap.error, 'Could not save your answer.')} Re-open the page if the question changed.</p> : null}
    </div>
  )
}

function ReviewCard({ review, selected }: { review: AssignedReview; selected: boolean }) {
  const client = useQueryClient()
  const section = useRef<HTMLElement>(null)
  const [choice, setChoice] = useState<ReviewAnswer | ''>(review.answer ?? '')
  useEffect(() => {
    if (selected) section.current?.scrollIntoView({ block: 'start' })
  }, [selected])
  const save = useMutation({
    mutationFn: () => {
      if (!choice) throw new Error('Choose an answer first.')
      return answerReview(review.id, review.revision, choice)
    },
    onSuccess: async () => { await client.invalidateQueries({ queryKey: ['assigned-reviews'] }) },
  })
  // AH2 (#401): the admin closes a question nothing is left to do about, or reopens it.
  const settle = useMutation({
    mutationFn: (to: 'close' | 'reopen') => (to === 'close' ? closeReview : reopenReview)(review.id, review.revision),
    onSuccess: async () => {
      await client.invalidateQueries({ queryKey: ['assigned-reviews'] })
      await client.invalidateQueries({ queryKey: ['needs-you'] })
    },
  })
  return (
    <section ref={section} id={`review-${review.id}`} aria-labelledby={`title-${review.id}`}
      className={`archive-panel scroll-mt-24 space-y-3 p-4 ${selected ? 'ring-2 ring-primary' : ''}`}>
      <h2 id={`title-${review.id}`} className="font-display text-lg font-semibold">{review.title}</h2>
      <p className="text-xs text-muted-foreground">For {review.assigneeName} · {statusLabel(review)}</p>
      <p>{review.question}</p>
      <p className="text-sm text-muted-foreground">{review.evidence}</p>
      {isDiary(review)
        ? (review.kind === 'diary_correction' && review.movieId ? <Link to={`/movies/${review.movieId}`} className="inline-flex min-h-11 items-center text-sm text-primary hover:underline">Open the film it is recorded on</Link> : null)
        : review.movieId ? <Link to={`/movies/${review.movieId}`} className="inline-flex min-h-11 items-center text-sm text-primary hover:underline">Inspect the film and copies</Link> : <p className="text-sm">The film is no longer available. Craig needs to check this review.</p>}
      {review.answer ? <p role="status" className="text-sm">Recorded answer: {review.choices.find(option => option.value === review.answer)?.label}</p> : null}
      {review.canAnswer && isDiary(review) ? <DiaryChoices review={review} /> : null}
      {review.canAnswer && !isDiary(review) ? (
        <form onSubmit={(event) => { event.preventDefault(); save.mutate() }} className="space-y-3">
          <fieldset disabled={save.isPending} className="space-y-1">
            <legend className="text-sm font-semibold">Your observation</legend>
            {review.choices.map(option => (
              <label key={option.value} className="flex min-h-11 cursor-pointer items-center gap-3 text-sm">
                <input type="radio" name={`choice-${review.id}`} value={option.value} checked={choice === option.value}
                  onChange={() => setChoice(option.value)} />
                {option.label}
              </label>
            ))}
          </fieldset>
          <p className="text-xs text-muted-foreground">Saving records your answer. It does not change the film, move copies or rewrite prices.</p>
          <Button type="submit" disabled={!choice || save.isPending}>{save.isPending ? 'Saving…' : 'Save observation'}</Button>
          {save.isSuccess ? <p role="status" className="text-sm">Observation saved. The review stays visible until the catalogue work is resolved.</p> : null}
          {save.isError ? <p role="alert" className="text-sm text-destructive">{queryErrorMessage(save.error, 'Could not save your observation.')} Re-open the page if the review changed.</p> : null}
        </form>
      ) : null}
      {review.status === 'changed' ? <p className="text-sm">The current record differs from this question. Craig needs to review it before another answer.</p> : null}
      {review.canClose ? (
        <div className="space-y-1 border-t border-border pt-3">
          <p className="text-xs text-muted-foreground">Nothing left to do? Closing takes it off everyone’s Needs you. It stays on record, and you can reopen it.</p>
          <Button type="button" variant="secondary" disabled={settle.isPending} onClick={() => settle.mutate('close')}>{settle.isPending ? 'Closing…' : 'Close this question'}</Button>
        </div>
      ) : null}
      {review.canReopen ? (
        <Button type="button" variant="ghost" disabled={settle.isPending} onClick={() => settle.mutate('reopen')}>{settle.isPending ? 'Reopening…' : 'Reopen'}</Button>
      ) : null}
      {settle.isError ? <p role="alert" className="text-sm text-destructive">{queryErrorMessage(settle.error, 'That could not be saved.')} Re-open the page if the question changed.</p> : null}
    </section>
  )
}

/** AE8 (#355): every item on Needs you, each saying whose it is. One read, shared with Home's
 *  row. Since AF1 (#372) Craig's list carries the app's problems and the lines sent to him. Since
 *  AQ2 (#445) it is two lists: "Yours", every row Home shows, and "Waiting on others", which Home
 *  no longer shows: the other keeper's items, and a question waiting on the admin. */
function EverythingWaiting() {
  const { profile } = useAuth()
  const admin = profile?.role === 'admin'
  const query = useQuery({ queryKey: ['needs-you', profile?.id], queryFn: fetchNeedsYou, enabled: Boolean(profile) })
  const attention = useQuery({ queryKey: ['attention'], queryFn: fetchAttention, enabled: admin })
  const app = admin && attention.data ? attentionRows(attention.data, profile?.id) : []
  const { invites, answered } = useNightInvites(query.data?.nightInvites)
  const { watches, onWatched, onTripWatched } = useDidYouWatch(query.data?.didYouWatch, profile?.id, query.data?.tripDidYouWatch)
  const rows = query.data ? needsYouRows({ ...query.data, nightInvites: invites, didYouWatch: watches }, profile, app) : []
  const { yours, others } = byWhose(rows)
  const state = listState(query, rows.length === 0)
  return (
    <section aria-labelledby="needs-you-everything" className="archive-panel p-4">
      <h2 id="needs-you-everything" className="font-display text-lg font-semibold">Everything waiting</h2>
      {state === 'ready' ? (
        <>
          <h3 id="needs-you-yours" className="mt-3 text-sm font-semibold text-muted-foreground">Yours</h3>
          {yours.length > 0
            ? <NeedsYouList rows={yours} onNightAnswered={answered} onWatched={onWatched} onTripWatched={onTripWatched} className="mt-1" />
            : <p className="mt-1 text-sm text-muted-foreground">Nothing is waiting on you.</p>}
          {others.length > 0 ? (
            <>
              <h3 id="needs-you-others" className="mt-4 text-sm font-semibold text-muted-foreground">Waiting on others</h3>
              <NeedsYouList rows={others} onNightAnswered={answered} onWatched={onWatched} onTripWatched={onTripWatched} className="mt-1" />
            </>
          ) : null}
        </>
      ) : null}
      {state === 'loading' ? <p className="mt-1 text-sm text-muted-foreground">Loading what is waiting…</p> : null}
      {state === 'empty' ? <p className="mt-1 text-sm text-muted-foreground">Nothing is waiting on you.</p> : null}
      {state === 'offline' ? <p role="status" className="mt-1 text-sm">Not kept offline. Reconnect to see what is waiting.</p> : null}
      {state === 'error' ? <p role="alert" className="mt-1 text-sm text-destructive">{queryErrorMessage(query.error, 'Could not load what is waiting.')}</p> : null}
    </section>
  )
}

/** AI3 (#406): the questions already done when the page opened, to fold away below. One
 *  answered here stays in place, saying what its tap did, until the page is opened again. Since
 *  AQ4 (#447) every finished question folds, not only diary ones: a settled Titanic question no
 *  longer heads the list. */
function useDoneOnArrival(reviews: AssignedReview[] | undefined): ReadonlySet<string> {
  const arrived = useRef<ReadonlySet<string> | null>(null)
  if (reviews && arrived.current === null) {
    arrived.current = new Set(reviews.filter(isDone).map(review => review.id))
  }
  return arrived.current ?? new Set()
}

export default function AssignedReviewsPage() {
  const { profile } = useAuth()
  const [params] = useSearchParams()
  const admin = profile?.role === 'admin'
  const query = useQuery({
    queryKey: ['assigned-reviews', profile?.id, admin],
    queryFn: () => fetchAssignedReviews(admin),
    enabled: Boolean(profile),
  })
  const state = listState(query, (query.data?.length ?? 0) === 0)
  const doneOnArrival = useDoneOnArrival(query.data)
  const folded = query.data?.filter(review => doneOnArrival.has(review.id)) ?? []
  // AQ4: a link to a finished question opens the fold with it selected.
  const linked = params.get('review')
  const linkedFolded = folded.some(review => review.id === linked)
  return (
    <div className="page-shell-narrow space-y-5">
      <PageHeader eyebrow={admin ? 'Catalogue review' : 'Your account'} title="Needs you"
        description={admin
          ? 'Loans, cinema trips and reviews waiting, yours first, with the app’s problems. Only the person an item is for can act on it, except loans, which anyone who keeps the shelves can.'
          : 'Loans, cinema trips and reviews waiting, yours first. Only the person an item is for can act on it, except loans, which anyone who keeps the shelves can.'} />
      <nav aria-label="Other Needs you actions" className="flex gap-4 text-sm text-primary">
        {/* AG10 (UX54-04): 44 px tall, as every other target on the main screens. */}
        <Link to="/loans" className="inline-flex min-h-11 items-center">Loans</Link>
        <Link to="/movie-night" className="inline-flex min-h-11 items-center">Cinema trips</Link>
      </nav>
      <EverythingWaiting />
      {state === 'loading' ? <StatePanel tone="loading" title="Loading your reviews" /> : null}
      {state === 'offline' ? <StatePanel tone="offline" title="Reviews are unavailable offline" description="Reconnect to see the current records and save an observation." /> : null}
      {state === 'error' ? <StatePanel tone="error" title="Could not load reviews" description={queryErrorMessage(query.error, 'Please try again.')} /> : null}
      {state === 'empty' ? <StatePanel tone="empty" title="No assigned reviews" description={admin ? 'Your loans and cinema trips remain on Home and their own pages. Reviews are assigned from Administration.' : 'Your loans and cinema trips remain on Home and their own pages.'} /> : null}
      {state === 'ready' ? query.data?.filter(review => !doneOnArrival.has(review.id)).map(review => <ReviewCard key={`${review.id}:${review.revision}`} review={review} selected={params.get('review') === review.id} />) : null}
      {state === 'ready' && folded.length > 0 ? (
        <details className="archive-panel p-4" open={linkedFolded || undefined}>
          <summary className="flex min-h-11 cursor-pointer items-center font-semibold">Questions done ({folded.length})</summary>
          <div className="mt-3 space-y-3">
            {folded.map(review => <ReviewCard key={`${review.id}:${review.revision}`} review={review} selected={review.id === linked} />)}
          </div>
        </details>
      ) : null}
    </div>
  )
}
