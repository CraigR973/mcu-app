import { useState } from 'react'
import { useMutation, useQueryClient } from '@tanstack/react-query'
import { Plus } from 'lucide-react'
import type { MovieNightParticipant, MovieNightSession } from '@mcu/shared/movie-night'

import { PeoplePicker } from '@/components/cinemas/TripPickers'
import { NightSheet } from '@/components/movie-night/NightSheet'
import { ProfileAvatar } from '@/components/ProfileAvatar'
import { ShareTheLink } from '@/components/ShareTheLink'
import { Button } from '@/components/ui/button'
import { sendMovieNight } from '@/lib/movie-night-api'
import { putNight, shareNight } from '@/lib/movie-nights'
import { hasFinished } from '@/lib/night-stage'
import { othersIn, pickedLine } from '@/lib/night-words'
import { listNames } from '@/lib/people'
import { queryErrorMessage } from '@/lib/query-state'
import { toldLine, untold, untoldOnNight } from '@/lib/told'
import { cn } from '@/lib/utils'

const PLACE = 'flex flex-col items-center gap-1 px-0.5 text-center'

/**
 * Who is in, in one strip — AL2 (#422): how many films each has picked, who is choosing now, and
 * a way to ask somebody else. It replaces a line of names, a list of how far each had got and the
 * invite panel, which came to three blocks above the first film. Past four places it scrolls
 * sideways, narrow enough that the next one shows.
 *
 * Until somebody opens it, it says whether they have been told (AL3, #422). Nothing having reached
 * them, their place opens why, with the link to send. Since AL4, who has finished, and who can't
 * make it.
 */
export function NightPeople({ night, you, yourPicks, onAsk, onUntold }: {
  night: MovieNightSession
  you: string | undefined
  /** The reader's own count, from the list on screen, so it moves with the tap. */
  yourPicks: number
  onAsk: () => void
  onUntold: (person: MovieNightParticipant) => void
}) {
  const open = night.status === 'open'
  const me = night.people.find((person) => person.id === you)
  const people = [...(me ? [{ ...me, added: yourPicks }] : []), ...othersIn(night, you)]
  const width = people.length + (open ? 1 : 0) > 4 ? 'w-[4.75rem] shrink-0' : 'min-w-0 flex-1'
  return (
    <ul aria-label="Who’s in" className="-mx-4 flex overflow-x-auto px-4 py-1 sm:-mx-6 sm:px-6">
      {people.map((person) => {
        const here = open && person.id !== you && person.choosingNow === true
        const finished = open && hasFinished(person)
        // Once they have said no, how they heard no longer matters.
        const told = open && person.id !== you && !person.cantMakeIt ? (person.told ?? null) : null
        const missed = untold(told)
        const place = (
          <>
            <ProfileAvatar profileId={person.id} name={person.displayName} className={cn('h-10 w-10', here && 'ring-2 ring-success ring-offset-2 ring-offset-background', (missed || person.cantMakeIt) && 'opacity-60')} />
            <span className="w-full leading-tight">
              <span className="block truncate text-sm font-semibold">{person.id === you ? 'You' : person.displayName}</span>
              <span className={cn('block text-xs', told?.state === 'notTold' ? 'font-semibold text-warning' : 'text-muted-foreground', missed && 'underline underline-offset-2')}>
                {told ? toldLine(told) : pickedLine(person, person.id === you, !open)}
              </span>
              {here ? <span className="block text-xs font-semibold text-success">choosing now</span> : null}
              {finished ? <span className="block text-xs font-semibold text-muted-foreground">done</span> : null}
            </span>
          </>
        )
        return missed ? (
          <li key={person.id} className={width}>
            <button type="button" aria-haspopup="dialog" onClick={() => onUntold(person)} className={cn(PLACE, 'w-full rounded-md hover:bg-muted')}>{place}</button>
          </li>
        ) : <li key={person.id} className={cn(PLACE, width)}>{place}</li>
      })}
      {open ? (
        <li className={width}>
          <button type="button" onClick={onAsk} className={cn(PLACE, 'w-full rounded-md hover:bg-muted')}>
            <span className="grid h-10 w-10 place-items-center rounded-full border border-dashed border-input" aria-hidden><Plus className="h-5 w-5" /></span>
            <span className="text-sm font-semibold leading-tight">Ask <span className="block text-xs font-normal text-muted-foreground">someone</span></span>
          </button>
        </li>
      ) : null}
    </ul>
  )
}

/**
 * Ask somebody else to a night — Batch T4, snag 11; a sheet since AL2 (#422). Nobody is ticked to
 * begin with, and it goes only to whoever is (AJ2, #411). Asking puts them in the night and sends
 * a notification that opens it; the link, through the share sheet, does the same.
 */
export function AskSheet({ night, onClose }: { night: MovieNightSession; onClose: () => void }) {
  const queryClient = useQueryClient()
  const [chosen, setChosen] = useState<Set<string>>(() => new Set())
  const picked = night.invitable.filter((person) => chosen.has(person.id))
  const ask = useMutation({
    mutationFn: (userIds: string[]) => sendMovieNight(night.id, userIds),
    onSuccess: async (updated) => {
      await putNight(queryClient, updated)
      onClose()
    },
  })
  return (
    <NightSheet title="Ask someone" detail="They get a notification that opens this night. The link does the same." onClose={onClose}>
      {night.invitable.length > 0 ? (
        <div className="space-y-3">
          <PeoplePicker
            people={night.invitable.map((person) => ({ profileId: person.id, displayName: person.displayName, isYou: false }))}
            chosen={chosen}
            onChange={setChosen}
            disabled={ask.isPending}
          />
          <Button type="button" className="w-full" onClick={() => ask.mutate(picked.map((person) => person.id))} disabled={ask.isPending || picked.length === 0}>
            {picked.length > 0 ? `Ask ${listNames(picked.map((person) => person.displayName))}` : 'Choose who to ask'}
          </Button>
        </div>
      ) : (
        <p className="text-sm text-muted-foreground">Everyone who uses the app is already in this night.</p>
      )}
      {ask.isError ? <p role="alert" className="mt-2 text-sm text-destructive">{queryErrorMessage(ask.error, 'They could not be asked. Try again.')}</p> : null}
      <div className="mt-2"><ShareTheLink share={() => shareNight(night)} /></div>
    </NightSheet>
  )
}

/** Why nothing has reached somebody asked to a night, and the link to send instead — AL3 (#422). */
export function UntoldSheet({ night, person, onClose }: { night: MovieNightSession; person: MovieNightParticipant; onClose: () => void }) {
  if (!person.told) return null
  return (
    <NightSheet
      title={`${person.displayName} hasn’t been told${person.told.state === 'held' ? ' yet' : ''}`}
      detail={untoldOnNight(person.told, person.displayName)}
      onClose={onClose}
    >
      <ShareTheLink variant="default" share={() => shareNight(night)} />
    </NightSheet>
  )
}
