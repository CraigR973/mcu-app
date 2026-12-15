import { z } from 'zod'

/**
 * AJ4 (#417): a person's Letterboxd export, brought in from Settings or the setup wizard.
 *
 * **A module of its own, imported as `@mcu/shared/diary-import`**, as `@mcu/shared/people` is:
 * the package's index is in the web's entry chunk, which has a few hundred bytes of its budget
 * left (#393), and only the wizard and Settings read this.
 *
 * Counts only: no line of the diary ever comes back from the API (#161).
 */

/** `none` before an upload; `planning` while its films are matched; `ready` with the plan;
 *  `importing`; then `done`, or `failed` with `problem` in words for the person. */
export const diaryImportStateSchema = z.enum(['none', 'planning', 'ready', 'importing', 'done', 'failed'])

export const diaryImportSchema = z.object({
  state: diaryImportStateSchema,
  lines: z.number().int().min(0),
  filmsMatched: z.number().int().min(0),
  alreadyHere: z.number().int().min(0),
  toLog: z.number().int().min(0),
  toAsk: z.number().int().min(0),
  notFound: z.number().int().min(0),
  logged: z.number().int().min(0),
  asked: z.number().int().min(0),
  problem: z.string().nullable(),
})

export type DiaryImportState = z.infer<typeof diaryImportStateSchema>
export type DiaryImport = z.infer<typeof diaryImportSchema>
