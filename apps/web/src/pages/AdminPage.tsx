import { Link } from 'react-router'
import { AssignReviewsPanel } from '@/components/admin/AssignReviewsPanel'
import { PageHeader } from '@/components/ui/page-header'
import { adminNavItems } from '@/lib/nav-items'

/**
 * Administration: Craig's tools in one place, and assigning reviews (AG3, UX54-03).
 *
 * **A page of its own since 22 Dec (#436)**, loaded when opened, as every other page is. It was
 * written inside `App.tsx`, which put the assign panel and its calls in the entry chunk, the one
 * script a first open must download (#393), for a screen only an admin opens.
 */
export default function AdminPage() {
  return (
    <div className="page-shell">
      <PageHeader eyebrow="Craig’s tools" title="Administration" description="Collection maintenance, audit and private sharing controls in one place." />
      <div className="grid gap-px overflow-hidden rounded-lg border border-border bg-border sm:grid-cols-2 xl:grid-cols-3">
        {adminNavItems.filter((item) => item.path !== '/admin').map(({ label, path, icon: Icon }) => (
          <Link key={path} to={path} className="group flex min-h-32 flex-col justify-between bg-card p-5 transition-colors hover:bg-muted">
            <Icon className="h-5 w-5 text-primary" aria-hidden />
            <span><span className="block font-display text-lg font-semibold text-foreground">{label}</span><span className="mt-1 block text-xs text-muted-foreground">Open {label.toLowerCase()}</span></span>
          </Link>
        ))}
      </div>
      {/* AG3 (UX54-03): assigning reviews is an admin's tool, not a card on Needs you. */}
      <div className="mt-6"><AssignReviewsPanel /></div>
    </div>
  )
}
