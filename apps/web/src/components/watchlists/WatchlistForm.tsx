import { useId, useState } from 'react'
import type { MovieNightPerson } from '@mcu/shared/movie-night'

import { PeoplePicker } from '@/components/cinemas/TripPickers'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'

/** A watchlist's name and who else is on it: at least one other person. */
export function WatchlistForm({ people, initial, save, busy, problem, onSave }: {
  people: MovieNightPerson[]
  initial?: { name: string; userIds: string[] }
  save: string
  busy: boolean
  problem: string | null
  onSave: (name: string, userIds: string[]) => void
}) {
  const id = useId()
  const [name, setName] = useState(initial?.name ?? '')
  const [asked, setAsked] = useState<ReadonlySet<string>>(() => new Set(initial?.userIds))
  const chosen = people.filter((person) => asked.has(person.id)).map((person) => person.id)
  const missing = !name.trim() ? 'Give it a name' : chosen.length === 0 ? 'Choose who’s on it' : null
  return (
    <form className="space-y-4" onSubmit={(event) => { event.preventDefault(); if (!missing) onSave(name.trim(), chosen) }}>
      <div className="space-y-1.5">
        <label htmlFor={id} className="field-label">Name</label>
        <Input id={id} value={name} maxLength={80} placeholder="Such as Friday horrors" onChange={(event) => setName(event.target.value)} disabled={busy} />
      </div>
      <fieldset className="space-y-2">
        <legend className="field-label">Who’s on it with you?</legend>
        <PeoplePicker
          people={people.map((person) => ({ profileId: person.id, displayName: person.displayName, isYou: false }))}
          chosen={asked}
          onChange={setAsked}
          disabled={busy}
        />
      </fieldset>
      <Button type="submit" className="min-h-11 w-full" disabled={busy || missing !== null}>{missing ?? save}</Button>
      {problem ? <p role="alert" className="text-sm text-destructive">{problem}</p> : null}
    </form>
  )
}
