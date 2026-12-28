import { useState } from 'react'

import { posterUrl } from '@/lib/api-core'
import { cn } from '@/lib/utils'

interface PosterProps {
  path: string | null
  title: string
  size?: string
  decorative?: boolean
  className?: string
  eager?: boolean
}

/** One poster contract: 2:3 artwork, local fallback, useful alt text only when the
 * image is not already described by adjacent link text.
 *
 * The box is the span's, not the picture's, and `className` styles the span. WebKit draws a
 * failed picture square until its placeholder loads, whatever ratio it is given, which moved
 * what sits below it from under a tap (#467). A picture that fills a box cannot.
 *
 * `flex` stretches the picture to the box. `h-full` would not do: inside a border WebKit makes it
 * 2 px too tall. Nor would `absolute`: a positioned box draws its shadow over the text below. */
export function Poster({ path, title, size = 'w342', decorative = false, className, eager = false }: PosterProps) {
  const [failed, setFailed] = useState(false)
  const src = failed ? '/placeholder-poster.svg' : posterUrl(path, size)

  return (
    <span className={cn('flex aspect-[2/3] overflow-hidden bg-muted', className)}>
      <img
        src={src}
        alt={decorative ? '' : `${title} poster`}
        loading={eager ? 'eager' : 'lazy'}
        decoding="async"
        className="w-full min-w-0 object-cover"
        onError={() => setFailed(true)}
      />
    </span>
  )
}
