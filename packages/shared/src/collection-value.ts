import { z } from 'zod'

import { collectionValueSchema } from './schemas'

export const collectionValueSummarySchema = collectionValueSchema
  .pick({
    total: true,
    currency: true,
    discs: true,
    pricedDiscs: true,
    salesBackedDiscs: true,
  })
  .extend({
    /** AS3 (MK61-07): the oldest and newest price behind the estimate, so a member can tell
     *  its age. Defaulted so Home parses an API a deploy behind. */
    checkedFrom: z.string().nullable().default(null),
    checkedTo: z.string().nullable().default(null),
  })

export type CollectionValueSummary = z.infer<typeof collectionValueSummarySchema>
