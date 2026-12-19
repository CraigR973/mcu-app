import { collectionValueSummarySchema, type CollectionValueSummary } from '@mcu/shared/collection-value'

import { parseOrThrowApiError } from '@/lib/api'
import { authFetch } from '@/lib/auth-tokens'

/** Home's own read. Import it from the lazy page so the initial app bundle stays within budget. */
export async function fetchCollectionValueSummary(): Promise<CollectionValueSummary> {
  return parseOrThrowApiError(await authFetch('/collection/value/summary'), collectionValueSummarySchema)
}
