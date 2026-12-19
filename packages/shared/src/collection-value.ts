import type { z } from 'zod'

import { collectionValueSchema } from './schemas'

export const collectionValueSummarySchema = collectionValueSchema.pick({
  total: true,
  currency: true,
  discs: true,
  pricedDiscs: true,
  salesBackedDiscs: true,
})

export type CollectionValueSummary = z.infer<typeof collectionValueSummarySchema>
