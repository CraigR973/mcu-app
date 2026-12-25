import { useState } from 'react'
import { useMutation, useQuery } from '@tanstack/react-query'
import type { EraseEffect, Erased, PersonRow } from '@mcu/shared/people'

import { Button } from '@/components/ui/button'
import { Dialog } from '@/components/ui/dialog'
import { Input } from '@/components/ui/input'
import { ERASED_NAME, lineText, sameName } from '@/lib/erase'
import { erasePerson, fetchErasePlan } from '@/lib/people-api'
import { queryErrorMessage } from '@/lib/query-state'

const HEADINGS: Record<EraseEffect, string> = {
  deleted: 'Deleted',
  reassigned: 'Moved to you',
  renamed: `Their name replaced with “${ERASED_NAME}”`,
  unlinked: 'Kept, without their name',
}
const ORDER: EraseEffect[] = ['deleted', 'reassigned', 'renamed', 'unlinked']

/**
 * AS6 (PV59-03): "Remove and erase", for a paused person. The dry run comes first, every
 * table's count as the API reads it, then the erase runs at those exact counts once their name
 * is typed; if anything changed in between, the API refuses and the counts are read again.
 * Each real use is at the owner's word (#452).
 */
export function EraseDialog({ person, onClose, onErased }: {
  person: PersonRow
  onClose: () => void
  onErased: (erased: Erased) => void
}) {
  const [typed, setTyped] = useState('')
  const plan = useQuery({
    queryKey: ['erase-plan', person.id],
    queryFn: () => fetchErasePlan(person.id),
    staleTime: 0,
    gcTime: 0,
  })
  const erase = useMutation({
    mutationFn: (fingerprint: string) => erasePerson(person.id, { confirmName: typed, fingerprint }),
    onSuccess: onErased,
    onError: () => void plan.refetch(),
  })
  const name = person.displayName
  const data = plan.data
  const blocked = (data?.blockers.length ?? 0) > 0
  const ready = Boolean(data) && !blocked && sameName(typed, name) && !erase.isPending

  return (
    <Dialog open onClose={onClose} label={`Remove and erase ${name}`}>
      <div className="max-h-[85vh] space-y-4 overflow-y-auto p-5">
        <h2 className="font-display text-xl font-semibold text-foreground">Remove and erase {name}?</h2>
        <p className="text-sm leading-6 text-muted-foreground">
          This deletes their account and what the app holds of them. It can&rsquo;t be undone.
          Weekly backup copies made before today still hold them until those copies are deleted,
          within 90 days.
        </p>
        {plan.isPending && <p className="text-sm text-muted-foreground">Counting what they hold…</p>}
        {plan.isError && (
          <p role="alert" className="text-sm text-destructive">
            {queryErrorMessage(plan.error, 'The counts could not be read.')}
          </p>
        )}
        {data && (
          <div className="space-y-3" aria-label="What the erase does">
            {ORDER.map((effect) => {
              const lines = data.lines.filter((line) => line.effect === effect)
              if (lines.length === 0) return null
              return (
                <section key={effect} aria-label={HEADINGS[effect]}>
                  <h3 className="field-label">{HEADINGS[effect]}</h3>
                  <ul className="list-disc space-y-0.5 pl-5 text-sm text-foreground">
                    {lines.map((line) => <li key={`${line.table}-${line.effect}`}>{lineText(line)}</li>)}
                  </ul>
                </section>
              )
            })}
            {data.lines.some((line) => line.others > 0) && (
              <p className="text-xs text-muted-foreground">
                Other people&rsquo;s rows go with what this person started, such as a cinema trip they proposed.
              </p>
            )}
            <p className="text-xs text-muted-foreground">
              Messages already sent to other people stay with them, and questions already sent to
              Anthropic for the assistant are beyond the app&rsquo;s reach.
            </p>
          </div>
        )}
        {data && blocked && (
          <ul role="alert" className="space-y-1 text-sm text-destructive">
            {data.blockers.map((blocker) => <li key={blocker}>{blocker}</li>)}
          </ul>
        )}
        {data && !blocked && (
          <form
            className="space-y-2"
            onSubmit={(event) => {
              event.preventDefault()
              if (ready) erase.mutate(data.fingerprint)
            }}
          >
            <label htmlFor={`erase-${person.id}`} className="field-label">Type their name to confirm</label>
            <Input
              id={`erase-${person.id}`}
              value={typed}
              onChange={(event) => {
                setTyped(event.target.value)
                erase.reset()
              }}
              autoComplete="off"
              autoCapitalize="words"
            />
            {erase.isError && (
              <p role="alert" className="text-sm text-destructive">
                {queryErrorMessage(erase.error, 'They were not erased.')}
              </p>
            )}
            <div className="flex flex-wrap gap-2 pt-1">
              <Button type="submit" variant="destructive" disabled={!ready}>
                {erase.isPending ? 'Erasing…' : `Erase ${name}`}
              </Button>
              <Button type="button" variant="ghost" onClick={onClose}>
                Cancel
              </Button>
            </div>
          </form>
        )}
        {data && blocked && (
          <Button type="button" variant="ghost" onClick={onClose}>
            Close
          </Button>
        )}
      </div>
    </Dialog>
  )
}
