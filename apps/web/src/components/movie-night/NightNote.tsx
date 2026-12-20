import type { ReactNode } from 'react'
import type { MovieNightParticipant, MovieNightSession } from '@mcu/shared/movie-night'

import { ProfileAvatar } from '@/components/ProfileAvatar'
import { ShareTheLink } from '@/components/ShareTheLink'
import { shareNight } from '@/lib/movie-nights'
import { notOpenedLine } from '@/lib/night-stage'

/** One thing to know about somebody else on a night, with what can be done about it — AL4 (#422). */
export function NightNote({ people, children, action }: { people: MovieNightParticipant[]; children: ReactNode; action?: ReactNode }) {
  return (
    <div className="flex flex-wrap items-center gap-x-3 gap-y-2 rounded-lg bg-muted px-3 py-2 text-left text-sm">
      <span className="flex shrink-0 -space-x-2">
        {people.slice(0, 3).map((person) => <ProfileAvatar key={person.id} profileId={person.id} name={person.displayName} className="h-8 w-8 ring-2 ring-muted" />)}
      </span>
      <p className="min-w-[6.5rem] flex-1">{children}</p>
      {action ? <div className="shrink-0">{action}</div> : null}
    </div>
  )
}

/** Who was asked and has not opened the night. Nobody waits for them, and the link may be what
 *  reaches them. */
export function NotOpenedNote({ night, people }: { night: MovieNightSession; people: MovieNightParticipant[] }) {
  if (people.length === 0) return null
  return (
    <NightNote people={people} action={<ShareTheLink small share={() => shareNight(night)} />}>
      {notOpenedLine(people)}
    </NightNote>
  )
}
