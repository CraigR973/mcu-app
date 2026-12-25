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

/**
 * AS5 (PV59-01, decision 1 of #452): each person's diary, ratings included, is on their page and
 * in Recent activity for everyone signed in. The owner chose to say so where a person decides
 * (setup, the Letterboxd step, Watch history, Privacy) rather than narrow who sees it: the same
 * diary is public on Letterboxd, which the weekly sync needs. Before, setup said "your own watch
 * history", which reads as private.
 */
export const DIARY_DISCLOSURE = 'Everyone using the app sees what you watched and your ratings.'

/**
 * AS6 (PV59-03): the link to the members' notice on the Privacy page, from setup's Welcome and
 * from You. What is kept, who sees it, where it goes, and how to leave.
 */
export const PRIVACY_LINK = 'What the app keeps about you, and how to leave'
/** The same link as a row on You, where a row is one line on a phone. */
export const PRIVACY_ROW = 'Privacy, and how to leave'
