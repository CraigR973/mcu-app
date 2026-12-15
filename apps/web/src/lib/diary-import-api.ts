import { diaryImportSchema, type DiaryImport } from '@mcu/shared/diary-import'

import { parseOrThrowApiError } from '@/lib/api'
import { authFetch } from '@/lib/auth-tokens'

/**
 * AJ4 (#417): bringing in a person's own Letterboxd export.
 *
 * **A module of its own**, as `lib/people-api.ts` is: `lib/api.ts` is in the entry chunk, and
 * only the wizard and Settings need this. The contract test reads this file as it reads
 * `lib/api.ts`.
 */

export async function fetchDiaryImport(): Promise<DiaryImport> {
  return parseOrThrowApiError(await authFetch('/watch-history/import'), diaryImportSchema)
}

/** The file goes as the request's body, as it is: the API reads it into memory and never
 *  onto a disk, and keeps nothing of it once the import is written (#161). */
export async function startDiaryImport(file: Blob): Promise<DiaryImport> {
  return parseOrThrowApiError(
    await authFetch('/watch-history/import', {
      method: 'POST',
      body: file,
      headers: { 'Content-Type': 'application/octet-stream' },
    }),
    diaryImportSchema,
  )
}

export async function confirmDiaryImport(): Promise<DiaryImport> {
  return parseOrThrowApiError(
    await authFetch('/watch-history/import/confirm', { method: 'POST' }),
    diaryImportSchema,
  )
}

export async function discardDiaryImport(): Promise<DiaryImport> {
  return parseOrThrowApiError(
    await authFetch('/watch-history/import', { method: 'DELETE' }),
    diaryImportSchema,
  )
}
