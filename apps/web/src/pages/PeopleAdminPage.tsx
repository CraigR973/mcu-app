import { useState, type FormEvent } from 'react'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { Copy, Share2 } from 'lucide-react'
import type { AssistantLimits, PeopleResponse, PersonRow, SetupLinkIssued } from '@mcu/shared/people'

import { EraseDialog } from '@/components/admin/EraseDialog'
import { Badge } from '@/components/ui/badge'
import { Button } from '@/components/ui/button'
import { Dialog } from '@/components/ui/dialog'
import { Input } from '@/components/ui/input'
import { PageHeader } from '@/components/ui/page-header'
import { StatePanel } from '@/components/ui/state-panel'
import {
  addPerson,
  changePerson,
  fetchPeople,
  pausePerson,
  resetPerson,
  resumePerson,
  setAssistantLimits,
  setupLinkFor,
} from '@/lib/people-api'
import { erasedSummary } from '@/lib/erase'
import { listState, queryErrorMessage } from '@/lib/query-state'
import { cn, formatDate, formatDateTime } from '@/lib/utils'

const PEOPLE = ['admin-people'] as const
const ACCESS = { admin: 'Admin', full: 'Full access', member: 'Member' } as const
const STATE = { active: 'Active', paused: 'Paused', waiting: 'Waiting for setup' } as const
const STATE_TONE = { active: 'success', paused: 'warning', waiting: 'info' } as const
const WHAT_ACCESS_GIVES = {
  member:
    'Browses the collection, keeps a diary, starts and joins movie nights and cinema trips, and asks to borrow a disc. Can view prices paid and estimated values.',
  full: 'Everything but the admin tools, prices and values included.',
} as const

/** AS5 (UX62-05): the admin's line for a person whose Letterboxd diary read no entries. */
function readNothingLine(when: string): string {
  return `Letterboxd returned no diary entries for their username on ${formatDate(when)}. Ask them to check it is right and their diary is public.`
}

/**
 * AJ3 (#411): the admin's People screen. Everyone is listed with access, state and last sign-in;
 * a person is added with a one-time setup link, shown once. Nothing here changes an admin, and
 * the API refuses it if asked. AS6 (PV59-03): a paused person can be removed and erased, after a
 * dry run of what goes, table by table.
 */
export default function PeopleAdminPage() {
  const client = useQueryClient()
  const query = useQuery({ queryKey: PEOPLE, queryFn: fetchPeople })
  const [issued, setIssued] = useState<SetupLinkIssued | null>(null)
  const [erasing, setErasing] = useState<PersonRow | null>(null)
  const [erased, setErased] = useState<string | null>(null)
  const items = query.data?.items ?? []
  const state = listState(query, items.length === 0)

  return (
    <div className="page-shell-narrow space-y-7">
      <PageHeader
        eyebrow="Administrator"
        title="People"
        description="Who can sign in, and what each person may do. Someone new gets a one-time link to choose their PIN."
      />
      {erased && (
        <p role="status" className="archive-panel p-4 text-sm text-foreground">{erased}</p>
      )}
      <AddPerson onIssued={setIssued} />
      {state === 'loading' && <StatePanel tone="loading" title="Loading people…" compact />}
      {state === 'offline' && (
        <StatePanel tone="offline" title="You’re offline" description="People load when you reconnect." compact />
      )}
      {state === 'error' && (
        <StatePanel
          tone="error"
          title="Could not load people"
          description={queryErrorMessage(query.error, 'Try again shortly.')}
          compact
        />
      )}
      {state === 'ready' && query.data && (
        <ul className="space-y-3" aria-label="Everyone">
          {items.map((person) => (
            <li key={person.id}>
              <PersonCard
                person={person}
                houseMaximum={query.data.houseMaximum}
                onIssued={setIssued}
                onErase={setErasing}
              />
            </li>
          ))}
        </ul>
      )}
      {issued && <LinkShownOnce key={issued.setupToken} issued={issued} onClose={() => setIssued(null)} />}
      {erasing && (
        <EraseDialog
          key={erasing.id}
          person={erasing}
          onClose={() => setErasing(null)}
          onErased={(done) => {
            client.setQueryData<PeopleResponse>(PEOPLE, (old) =>
              old && { ...old, items: old.items.filter((item) => item.id !== done.personId) },
            )
            setErased(erasedSummary(erasing.displayName, done))
            setErasing(null)
          }}
        />
      )}
    </div>
  )
}

function AddPerson({ onIssued }: { onIssued: (issued: SetupLinkIssued) => void }) {
  const client = useQueryClient()
  const [name, setName] = useState('')
  const [access, setAccess] = useState<'member' | 'full'>('member')
  const add = useMutation({
    mutationFn: () => addPerson({ displayName: name, access }),
    onSuccess: (issued) => {
      setName('')
      setAccess('member')
      void client.invalidateQueries({ queryKey: PEOPLE })
      onIssued(issued)
    },
  })

  function submit(event: FormEvent) {
    event.preventDefault()
    add.mutate()
  }

  return (
    <form onSubmit={submit} className="archive-panel space-y-4 p-4 sm:p-5" aria-labelledby="add-person">
      <h2 id="add-person" className="font-display text-xl font-semibold text-foreground">Add a person</h2>
      <div>
        <label htmlFor="person-name" className="field-label">Name</label>
        <Input
          id="person-name"
          value={name}
          onChange={(event) => setName(event.target.value)}
          autoComplete="off"
          autoCapitalize="words"
          required
          maxLength={100}
        />
        <p className="field-hint">They sign in with this name, and no two people share one.</p>
      </div>
      <fieldset>
        <legend className="field-label">Access</legend>
        <Choice options={['member', 'full']} value={access} onChange={setAccess} />
        <p className="field-hint">{WHAT_ACCESS_GIVES[access]}</p>
      </fieldset>
      {add.isError && (
        <p role="alert" className="text-sm text-destructive">{queryErrorMessage(add.error, 'Could not add them.')}</p>
      )}
      <Button type="submit" disabled={add.isPending || name.trim() === ''}>
        {add.isPending ? 'Adding…' : 'Add and make a setup link'}
      </Button>
    </form>
  )
}

function Choice<T extends 'member' | 'full'>({ options, value, onChange, disabled }: {
  options: T[]
  value: T
  onChange: (value: T) => void
  disabled?: boolean
}) {
  return (
    <div className="flex flex-wrap gap-1.5">
      {options.map((option) => (
        <button
          key={option}
          type="button"
          disabled={disabled}
          onClick={() => onChange(option)}
          aria-pressed={value === option}
          className={cn(
            'touch-target min-h-10 rounded-md border px-3 py-2 text-xs font-semibold transition-colors disabled:opacity-50',
            value === option
              ? 'border-primary bg-primary text-primary-foreground'
              : 'border-border text-muted-foreground hover:bg-muted hover:text-foreground',
          )}
        >
          {ACCESS[option]}
        </button>
      ))}
    </div>
  )
}

function PersonCard({ person, houseMaximum, onIssued, onErase }: {
  person: PersonRow
  houseMaximum: AssistantLimits
  onIssued: (issued: SetupLinkIssued) => void
  onErase: (person: PersonRow) => void
}) {
  const client = useQueryClient()
  const put = (row: PersonRow) =>
    client.setQueryData<PeopleResponse>(PEOPLE, (old) =>
      old && { ...old, items: old.items.map((item) => (item.id === row.id ? row : item)) },
    )
  const change = useMutation({
    mutationFn: (input: { access?: 'full' | 'member'; keepsShelves?: boolean }) => changePerson(person.id, input),
    onSuccess: put,
  })
  const pause = useMutation({
    mutationFn: () => (person.state === 'paused' ? resumePerson(person.id) : pausePerson(person.id)),
    onSuccess: put,
  })
  const reset = useMutation({
    mutationFn: () => resetPerson(person.id),
    onSuccess: (issued) => {
      put(issued.person)
      onIssued(issued)
    },
  })
  const failed = [change, pause, reset].find((mutation) => mutation.isError)
  const busy = change.isPending || pause.isPending || reset.isPending
  const name = person.displayName

  function askForReset() {
    const question =
      person.state === 'waiting'
        ? `Make a new setup link for ${name}? Any earlier link stops working.`
        : `Reset ${name}’s PIN? They’re signed out everywhere, and need the new setup link to sign in again.`
    if (window.confirm(question)) reset.mutate()
  }

  return (
    <article className="archive-panel space-y-4 p-4 sm:p-5" aria-label={name}>
      <div className="flex flex-wrap items-center gap-2">
        <h3 className="font-display text-lg font-semibold text-foreground">{name}</h3>
        {person.isYou && <Badge tone="primary">You</Badge>}
        <Badge>{ACCESS[person.access]}</Badge>
        <Badge tone={STATE_TONE[person.state]}>{STATE[person.state]}</Badge>
      </div>
      <div className="space-y-1 text-sm text-muted-foreground">
        <p>{person.lastSignInUtc ? `Last signed in ${formatDateTime(person.lastSignInUtc)}` : 'Never signed in'}</p>
        {person.letterboxdReadNothingUtc && (
          // AS5 (UX62-05): a member's diary read nothing, and only asking found it out.
          <p className="text-warning">{readNothingLine(person.letterboxdReadNothingUtc)}</p>
        )}
        {person.state === 'waiting' && (
          <p>
            {person.setupLinkExpiresUtc
              ? `Their setup link works until ${formatDateTime(person.setupLinkExpiresUtc)}.`
              : 'No setup link is live. Make a new one to send them.'}
          </p>
        )}
      </div>

      {person.access !== 'admin' && (
        <>
          <fieldset>
            <legend className="field-label">Access</legend>
            <Choice
              options={['member', 'full']}
              value={person.access}
              disabled={busy}
              onChange={(access) => {
                if (access !== person.access) change.mutate({ access })
              }}
            />
          </fieldset>
          {person.access === 'full' && (
            <label className="flex items-start gap-3 text-sm text-foreground">
              <input
                type="checkbox"
                className="mt-1 h-4 w-4"
                checked={person.keepsShelves}
                disabled={busy}
                onChange={(event) => change.mutate({ keepsShelves: event.target.checked })}
              />
              <span>
                Keeps the shelves
                <span className="block text-xs text-muted-foreground">Gets loan requests and the shelving jobs.</span>
              </span>
            </label>
          )}
          {person.assistantLimits && (
            <AssistantLimitsForm
              key={`${person.assistantLimits.dailyMessageCap}-${person.assistantLimits.dailyCostCapUsd}`}
              person={person}
              limits={person.assistantLimits}
              houseMaximum={houseMaximum}
              onSaved={put}
            />
          )}
          <div className="flex flex-wrap gap-2">
            <Button type="button" variant="outline" size="sm" disabled={busy} onClick={() => pause.mutate()}>
              {person.state === 'paused' ? 'Resume' : 'Pause'}
            </Button>
            <Button
              type="button"
              variant="outline"
              size="sm"
              disabled={busy || person.state === 'paused'}
              onClick={askForReset}
            >
              {person.state === 'waiting' ? 'New setup link' : 'Reset PIN'}
            </Button>
            {person.state === 'paused' && (
              <Button
                type="button"
                variant="outline"
                size="sm"
                className="border-destructive text-destructive hover:bg-destructive/10"
                disabled={busy}
                onClick={() => onErase(person)}
              >
                Remove and erase…
              </Button>
            )}
          </div>
          {person.state === 'paused' && (
            <p className="text-xs text-muted-foreground">
              Paused: signed out, sent nothing, and unable to sign in. Resume them to reset their PIN,
              or remove and erase them if they have asked to leave.
            </p>
          )}
          {failed && (
            <p role="alert" className="text-sm text-destructive">
              {queryErrorMessage(failed.error, 'That did not save.')}
            </p>
          )}
        </>
      )}
    </article>
  )
}

function AssistantLimitsForm({ person, limits, houseMaximum, onSaved }: {
  person: PersonRow
  limits: AssistantLimits
  houseMaximum: AssistantLimits
  onSaved: (row: PersonRow) => void
}) {
  const [messages, setMessages] = useState(String(limits.dailyMessageCap))
  const [dollars, setDollars] = useState(limits.dailyCostCapUsd)
  const save = useMutation({
    mutationFn: () =>
      setAssistantLimits(person.id, { dailyMessageCap: Number(messages), dailyCostCapUsd: dollars }),
    onSuccess: onSaved,
  })
  const messagesId = `messages-${person.id}`
  const dollarsId = `dollars-${person.id}`

  return (
    <form
      onSubmit={(event) => {
        event.preventDefault()
        save.mutate()
      }}
      className="space-y-2"
    >
      <p className="field-label">Assistant, each day</p>
      <div className="flex flex-wrap gap-3">
        <div className="w-28">
          <label htmlFor={messagesId} className="text-xs text-muted-foreground">Assistant calls</label>
          <Input
            id={messagesId}
            type="number"
            inputMode="numeric"
            min={1}
            max={houseMaximum.dailyMessageCap}
            required
            value={messages}
            onChange={(event) => setMessages(event.target.value)}
          />
        </div>
        <div className="w-28">
          <label htmlFor={dollarsId} className="text-xs text-muted-foreground">Dollars</label>
          <Input
            id={dollarsId}
            inputMode="decimal"
            pattern="[0-9]+(\.[0-9]{1,2})?"
            required
            value={dollars}
            onChange={(event) => setDollars(event.target.value)}
          />
        </div>
      </div>
      <p className="field-hint">
        At most {houseMaximum.dailyMessageCap} assistant calls and ${houseMaximum.dailyCostCapUsd} a day.
      </p>
      <Button type="submit" variant="outline" size="sm" disabled={save.isPending}>
        Save limits
      </Button>
      {save.isError && (
        <p role="alert" className="text-sm text-destructive">
          {queryErrorMessage(save.error, 'Those limits did not save.')}
        </p>
      )}
    </form>
  )
}

/** The link, shown once: closing this is the last time anyone sees it. */
function LinkShownOnce({ issued, onClose }: { issued: SetupLinkIssued; onClose: () => void }) {
  const [copied, setCopied] = useState(false)
  const link = setupLinkFor(issued.setupToken)
  const name = issued.person.displayName
  const canShare = typeof navigator.share === 'function'

  return (
    <Dialog open onClose={onClose} label={`Setup link for ${name}`}>
      <div className="space-y-4 p-5">
        <h2 className="font-display text-xl font-semibold text-foreground">Send {name} their setup link</h2>
        <p className="text-sm leading-6 text-muted-foreground">
          It works once, until {formatDateTime(issued.expiresUtc)}. This is the only time it is shown:
          once closed, it can&rsquo;t be shown again, though you can make a new one.
        </p>
        <input
          readOnly
          value={link}
          aria-label="Setup link"
          onFocus={(event) => event.currentTarget.select()}
          className="form-control font-mono text-xs"
        />
        <div className="flex flex-wrap gap-2">
          {canShare && (
            <Button
              type="button"
              onClick={() => {
                void navigator
                  .share({ title: 'The Real MCU', text: `${name}, here is your link to set up The Real MCU.`, url: link })
                  .catch(() => undefined)
              }}
            >
              <Share2 aria-hidden />
              Share
            </Button>
          )}
          <Button
            type="button"
            variant="outline"
            onClick={() => {
              void navigator.clipboard.writeText(link).then(
                () => setCopied(true),
                () => setCopied(false),
              )
            }}
          >
            <Copy aria-hidden />
            {copied ? 'Copied' : 'Copy'}
          </Button>
          <Button type="button" variant="ghost" onClick={onClose}>
            Done
          </Button>
        </div>
      </div>
    </Dialog>
  )
}
