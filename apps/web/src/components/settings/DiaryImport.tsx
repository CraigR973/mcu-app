import { useEffect, useRef } from 'react'
import { Link } from 'react-router'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { Check, FileUp, Loader2 } from 'lucide-react'
import type { DiaryImport as DiaryImportStatus, DiaryImportState } from '@mcu/shared/diary-import'

import { Button } from '@/components/ui/button'
import { StatePanel } from '@/components/ui/state-panel'
import {
  confirmDiaryImport,
  discardDiaryImport,
  fetchDiaryImport,
  startDiaryImport,
} from '@/lib/diary-import-api'
import { queryErrorMessage } from '@/lib/query-state'

const KEY = ['diary-import']
/** The two states the API is still working in, which the panel watches until they end. */
const WORKING: DiaryImportState[] = ['planning', 'importing']

function count(value: number, one: string, many: string): string {
  return `${value.toLocaleString()} ${value === 1 ? one : many}`
}

/**
 * AJ4 (#417): a person brings in their whole Letterboxd diary from its export.
 *
 * The weekly sync reads the public feed, which holds the last 50 entries and no more, so
 * everything before them comes from here: Letterboxd's export ZIP, or its `diary.csv`. The API
 * matches it in the background and shows the plan as counts; nothing is written until the
 * person taps, and a viewing already here is never written twice. Lines no rule can settle
 * wait in Needs you as questions. Settings → Watch history and the wizard's Letterboxd step
 * both show this.
 */
export function DiaryImport() {
  const queryClient = useQueryClient()
  const chooser = useRef<HTMLInputElement>(null)
  const current = useQuery({
    queryKey: KEY,
    queryFn: fetchDiaryImport,
    refetchInterval: (query) => (WORKING.includes(query.state.data?.state ?? 'none') ? 2000 : false),
  })
  const show = (next: DiaryImportStatus) => queryClient.setQueryData(KEY, next)
  const start = useMutation({ mutationFn: startDiaryImport, onSuccess: show })
  const confirm = useMutation({ mutationFn: confirmDiaryImport, onSuccess: show })
  const discard = useMutation({ mutationFn: discardDiaryImport, onSuccess: show })

  const state = current.data?.state
  useEffect(() => {
    if (state !== 'done') return
    // The import wrote watches and questions, which these read.
    for (const key of ['watch-history-status', 'watch-log', 'stats', 'memories', 'needs-you', 'assigned-reviews']) {
      void queryClient.invalidateQueries({ queryKey: [key] })
    }
  }, [state, queryClient])

  if (current.isPending) return <StatePanel compact tone="loading" title="Checking for an import" />
  if (current.isError) {
    return (
      <StatePanel
        compact
        tone="error"
        title="The diary import is unavailable"
        description={queryErrorMessage(current.error, 'Could not check for an import.')}
      />
    )
  }

  const plan = current.data
  const failure = start.error ?? confirm.error ?? discard.error

  return (
    <section className="space-y-3" aria-labelledby="diary-import-heading">
      <h4 id="diary-import-heading" className="text-sm font-semibold text-foreground">
        Bring in your whole diary
      </h4>

      {plan.state === 'none' || plan.state === 'failed' ? (
        <>
          <p className="text-sm leading-6 text-muted-foreground">
            The weekly sync reaches your last 50 entries. For everything before them, export your
            data from Letterboxd (Settings, then Import &amp; Export) and upload the ZIP it gives
            you, or the diary.csv inside it. Nothing is logged until you have seen what it holds.
          </p>
          {plan.state === 'failed' && plan.problem ? (
            <p role="alert" className="text-sm text-destructive">{plan.problem}</p>
          ) : null}
          <input
            ref={chooser}
            type="file"
            accept=".zip,.csv,application/zip,text/csv"
            aria-label="Letterboxd export file"
            className="sr-only"
            onChange={(event) => {
              const file = event.target.files?.[0]
              event.target.value = ''
              if (file) start.mutate(file)
            }}
          />
          <Button type="button" onClick={() => chooser.current?.click()} disabled={start.isPending}>
            {start.isPending ? <Loader2 className="animate-spin" aria-hidden /> : <FileUp aria-hidden />}
            {start.isPending ? 'Uploading' : 'Choose your export'}
          </Button>
        </>
      ) : null}

      {plan.state === 'planning' ? (
        <div className="space-y-3">
          <p role="status" className="flex items-center gap-2 text-sm text-foreground">
            <Loader2 className="h-4 w-4 animate-spin" aria-hidden />
            Reading your diary: {count(plan.lines, 'entry', 'entries')},{' '}
            {count(plan.filmsMatched, 'film', 'films')} matched so far.
          </p>
          <p className="text-xs text-muted-foreground">
            A long diary takes a few minutes. You can leave this page; it carries on.
          </p>
          <Button type="button" variant="ghost" onClick={() => discard.mutate()} disabled={discard.isPending}>
            Cancel
          </Button>
        </div>
      ) : null}

      {plan.state === 'ready' ? (
        <div className="space-y-3">
          <ul aria-label="What your diary holds" className="space-y-1 text-sm text-foreground">
            <li>{count(plan.lines, 'entry', 'entries')} in your diary</li>
            {plan.alreadyHere > 0 ? <li>{count(plan.alreadyHere, 'is', 'are')} already here</li> : null}
            <li>{count(plan.toLog, 'watch', 'watches')} to log</li>
            {plan.toAsk > 0 ? (
              <li>{count(plan.toAsk, 'film', 'films')} to ask you about, in Needs you</li>
            ) : null}
            {plan.notFound > 0 ? (
              <li>{count(plan.notFound, 'entry', 'entries')} no film could be found for, left out</li>
            ) : null}
          </ul>
          <div className="flex flex-wrap gap-2">
            {plan.toLog + plan.toAsk > 0 ? (
              <Button type="button" onClick={() => confirm.mutate()} disabled={confirm.isPending}>
                {confirm.isPending ? <Loader2 className="animate-spin" aria-hidden /> : null}
                Bring them in
              </Button>
            ) : null}
            <Button type="button" variant="ghost" onClick={() => discard.mutate()} disabled={discard.isPending}>
              {plan.toLog + plan.toAsk > 0 ? 'Cancel' : 'Done'}
            </Button>
          </div>
          {plan.toLog + plan.toAsk === 0 ? (
            <p className="text-sm text-muted-foreground">Everything in this diary is already here.</p>
          ) : null}
        </div>
      ) : null}

      {plan.state === 'importing' ? (
        <p role="status" className="flex items-center gap-2 text-sm text-foreground">
          <Loader2 className="h-4 w-4 animate-spin" aria-hidden />
          Logging your watches.
        </p>
      ) : null}

      {plan.state === 'done' ? (
        <div className="space-y-3">
          <p role="status" className="flex items-center gap-2 text-sm font-semibold text-success">
            <Check className="h-4 w-4" aria-hidden />
            Logged {count(plan.logged, 'watch', 'watches')}.
          </p>
          {plan.asked > 0 ? (
            <p className="text-sm text-foreground">
              {count(plan.asked, 'question is', 'questions are')} waiting for you in{' '}
              <Link to="/needs-you" className="font-semibold text-primary underline-offset-4 hover:underline">
                Needs you
              </Link>
              .
            </p>
          ) : null}
          <Button type="button" variant="ghost" onClick={() => discard.mutate()} disabled={discard.isPending}>
            Done
          </Button>
        </div>
      ) : null}

      {failure ? (
        <p role="alert" className="text-sm text-destructive">
          {queryErrorMessage(failure, 'That did not work. Try again.')}
        </p>
      ) : null}
    </section>
  )
}
