import type { UserRole } from '@mcu/shared'
import { useAuth } from '../context/auth'

/**
 * AJ1 (#411): **full access** is the admin and Mark's role, `viewer`. A member browses the
 * collection and keeps their own diary, nights and trips, but changes no discs or wants, so
 * their screens never offer those controls. The API refuses a member whatever a screen shows.
 */
export function hasFullAccess(role: UserRole | null | undefined): boolean {
  return role === 'admin' || role === 'viewer'
}

/** Whether the signed-in person has full access; false until their profile has loaded. */
export function useFullAccess(): boolean {
  const { profile } = useAuth()
  return hasFullAccess(profile?.role)
}
