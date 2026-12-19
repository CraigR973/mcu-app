import { useRef, useState } from 'react'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import type { CinemaFilmDetail, TripPerson } from '@mcu/shared'
import { Ticket } from 'lucide-react'
import { useNavigate } from 'react-router'

import { PeoplePicker } from '@/components/cinemas/TripPickers'
import { TripSheet } from '@/components/cinemas/TripSheet'
import { Button } from '@/components/ui/button'
import { useAuth } from '@/context/auth'
import { fetchInvitablePeople, proposeCinemaTrip } from '@/lib/api'
import { pickableTimes, tripPath } from '@/lib/cinema-trips'
import { listNames } from '@/lib/people'
import { queryErrorMessage } from '@/lib/query-state'

/**
 * "Propose a trip" on a film's page — AC5 (#345 §6). A sheet: pick one of this page's
 * confirmed, still-to-start times, pick people (everyone you can invite, none ticked), then ask
 * them. Since AL1 (#422) it opens on the day picked on the page, and the button names who is
 * asked. The trip opens once it is made.
 */
export function ProposeTrip({ detail, now, today, day, online }: {
  detail: CinemaFilmDetail; now: number; today: string
  /** The day picked on the page; null for all of them. */
  day: string | null
  online: boolean
}) {
  const [open, setOpen] = useState(false)
  if (pickableTimes(detail, now).length === 0) return null
  return (
    <>
      <Button type="button" variant="outline" className="w-full sm:w-auto" onClick={() => setOpen(true)}>
        <Ticket aria-hidden />Propose a trip
      </Button>
      {open ? <ProposeSheet detail={detail} now={now} today={today} day={day} online={online} onClose={() => setOpen(false)} /> : null}
    </>
  )
}

/** "Ask Mark and Sam"; past three, how many. */
function askWords(people: TripPerson[], chosen: ReadonlySet<string>): string {
  const names = people.filter((person) => chosen.has(person.profileId)).map((person) => person.displayName)
  if (names.length === 0) return 'Choose who to ask'
  return names.length > 3 ? `Ask ${String(names.length)} people` : `Ask ${listNames(names)}`
}

function ProposeSheet({ detail, now, today, day, online, onClose }: {
  detail: CinemaFilmDetail; now: number; today: string; day: string | null; online: boolean; onClose: () => void
}) {
  const { profile } = useAuth()
  const navigate = useNavigate()
  const queryClient = useQueryClient()
  const [showingId, setShowingId] = useState<string | null>(null)
  const [chosen, setChosen] = useState<Set<string>>(new Set())
  // One id per choice of time and people: the same send again, its answer lost, returns the
  // same trip; a different choice is a different send.
  const ids = useRef(new Map<string, string>())
  // AE6 (#355): asked for this film, so each person says whether they have seen it.
  const people = useQuery({
    queryKey: ['cinema-trip-people', profile?.id, detail.film.key],
    queryFn: () => fetchInvitablePeople(detail.film.key),
    enabled: Boolean(profile),
  })
  const send = useMutation({
    mutationFn: () => {
      const key = `${showingId ?? ''}|${[...chosen].sort().join(',')}`
      const clientRequestId = ids.current.get(key) ?? crypto.randomUUID()
      ids.current.set(key, clientRequestId)
      return proposeCinemaTrip({ clientRequestId, filmKey: detail.film.key, showingId: showingId ?? '', inviteeIds: [...chosen] })
    },
    onSuccess: (trip) => {
      queryClient.setQueryData(['cinema-trip', profile?.id, trip.id], trip)
      void queryClient.invalidateQueries({ queryKey: ['cinema-trips'] })
      navigate(tripPath(trip.id))
    },
  })
  const minutes = detail.film.runtimeMinutes

  return (
    <TripSheet
      title="Propose a trip"
      detail={`${detail.film.title}${minutes ? ` · ${String(Math.floor(minutes / 60))}h ${String(minutes % 60).padStart(2, '0')}m` : ''}`}
      times={{ days: pickableTimes(detail, now) }}
      today={today}
      start={{ day }}
      selected={showingId}
      onSelect={setShowingId}
      action={askWords(people.data?.people ?? [], chosen)}
      ready={chosen.size > 0}
      online={online}
      sending={send.isPending}
      error={send.isError ? { cause: send.error, fallback: 'The invitations could not be sent.' } : null}
      onSubmit={() => send.mutate()}
      onClose={onClose}
    >
      <fieldset className="space-y-2">
        <legend className="text-sm font-semibold">Who to ask</legend>
        {people.data ? (
          <PeoplePicker people={people.data.people} chosen={chosen} onChange={setChosen} disabled={send.isPending} seenKnown={people.data.seenKnown} />
        ) : people.isError ? (
          <p role="alert" className="text-sm text-destructive">{queryErrorMessage(people.error, 'Could not load who you can invite.')}</p>
        ) : (
          <p className="text-sm text-muted-foreground">Loading who you can ask…</p>
        )}
      </fieldset>
    </TripSheet>
  )
}
