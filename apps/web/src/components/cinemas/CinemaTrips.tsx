import { useQuery } from '@tanstack/react-query'
import type { CinemaTrip } from '@mcu/shared'

import { TripCard } from '@/components/cinemas/TripCard'
import { Fold } from '@/components/ui/fold'
import { useAuth } from '@/context/auth'
import { fetchCinemaTrips } from '@/lib/api'

/**
 * The reader's cinema trips — AC5 (#345 §6). Since AL5 (#422) the next ones are under "Coming up"
 * on the Movie night tab, after the open nights, and only the past ones are folded away below.
 */
export function useCinemaTrips() {
  const { profile } = useAuth()
  return useQuery({
    queryKey: ['cinema-trips', profile?.id],
    queryFn: fetchCinemaTrips,
    enabled: Boolean(profile),
    refetchOnWindowFocus: 'always',
  })
}

/** "Past trips (n)", closed; not drawn with none. */
export function PastTrips({ trips }: { trips: CinemaTrip[] }) {
  if (trips.length === 0) return null
  return (
    <Fold title={`Past trips (${String(trips.length)})`} label="Past trips">
      {trips.map((trip) => <li key={trip.id}><TripCard trip={trip} /></li>)}
    </Fold>
  )
}
