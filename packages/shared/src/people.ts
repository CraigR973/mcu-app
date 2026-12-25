import { z } from 'zod'

/**
 * AJ3 (#411): the People screen and one-time setup links.
 *
 * **A module of its own, imported as `@mcu/shared/people`, never through the package's
 * index.** The index is in the web's entry chunk, which has under 1 kB of its budget left
 * (#393): schemas only the People screen and the setup page read are downloaded with those
 * pages, when they are opened.
 */

/** `admin` is shown and never changed; `full` is the API's `viewer` role, as Mark has. */
export const personAccessSchema = z.enum(['admin', 'full', 'member'])

/** `waiting`: added, with no PIN yet, so not yet able to sign in. */
export const personStateSchema = z.enum(['active', 'paused', 'waiting'])

export const assistantLimitsSchema = z.object({
  dailyMessageCap: z.number().int().min(0),
  dailyCostCapUsd: z.string(),
})

export const personRowSchema = z.object({
  id: z.string().uuid(),
  displayName: z.string().min(1),
  access: personAccessSchema,
  state: personStateSchema,
  keepsShelves: z.boolean(),
  lastSignInUtc: z.string().nullable(),
  /** The admin reading the list: nothing is offered on this row, nor on any admin's. */
  isYou: z.boolean(),
  /** When a live link stops working. Never the link, which is shown once, when issued. */
  setupLinkExpiresUtc: z.string().nullable(),
  /** A member's limits, which the admin sets; `null` for anyone who sets their own. */
  assistantLimits: assistantLimitsSchema.nullable(),
  /** AS5 (UX62-05): when a sync of their Letterboxd username last read no diary entries; null
   *  otherwise. Never the username itself. */
  letterboxdReadNothingUtc: z.string().nullable().default(null),
})

export const peopleResponseSchema = z.object({
  items: z.array(personRowSchema),
  houseMaximum: assistantLimitsSchema,
})

/** A new link, shown once. The web builds `/setup#<setupToken>`: the fragment never reaches
 *  a server, so the link is in no server's log. */
export const setupLinkIssuedSchema = z.object({
  person: personRowSchema,
  setupToken: z.string().min(43),
  expiresUtc: z.string(),
})

export const setupLinkCheckSchema = z.object({
  displayName: z.string().min(1),
})

export type PersonAccess = z.infer<typeof personAccessSchema>
export type PersonState = z.infer<typeof personStateSchema>
export type AssistantLimits = z.infer<typeof assistantLimitsSchema>
export type PersonRow = z.infer<typeof personRowSchema>
export type PeopleResponse = z.infer<typeof peopleResponseSchema>
export type SetupLinkIssued = z.infer<typeof setupLinkIssuedSchema>
