import { useEffect, useState, type FormEvent } from 'react'
import { KeyRound, Loader2 } from 'lucide-react'
import { Link, useNavigate } from 'react-router'

import { BrandMark } from '@/components/brand/BrandMark'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { useAuth } from '@/context/auth'
import { ApiError } from '@/lib/api'
import { storeTokens } from '@/lib/auth-tokens'
import { checkSetupLink, completeSetup } from '@/lib/people-api'

/** The API's one refusal, said here too for a link that arrives with no token at all. */
const REFUSAL = "This setup link doesn't work. Ask for a new one."
const UNREACHABLE = 'Could not reach the archive. Check your connection and try again.'

type Stage =
  | { kind: 'checking' }
  | { kind: 'refused'; message: string }
  | { kind: 'unreachable' }
  | { kind: 'ready'; displayName: string }

/** What a refusal says: the API's own sentence, or a PIN rule's, which a 422 sends as a list. */
function refusalOf(error: unknown): string {
  if (!(error instanceof ApiError)) return UNREACHABLE
  if (Array.isArray(error.detail)) {
    const first: unknown = error.detail[0]
    const msg = typeof first === 'object' && first !== null ? (first as { msg?: unknown }).msg : null
    if (typeof msg === 'string') return msg.replace(/^Value error, /, '')
  }
  return error.message
}

/**
 * AJ3 (#411): where a one-time setup link lands. It names whose account the link sets up, takes
 * a PIN under the usual rules, signs the person in and opens the setup wizard.
 *
 * **The token is in the fragment** (`/setup#…`), which no server receives, Vercel's included. The
 * page reads it once and takes it out of the address bar, so it is in no history entry either.
 *
 * **Someone already signed in on this device signs out first,** through the ordinary sign-out,
 * which empties the offline queue: a write left from their session must never be sent as the new
 * person (#44).
 */
export default function SetupPage() {
  const { profile, isLoading, signOut, refresh } = useAuth()
  const navigate = useNavigate()
  const [token] = useState(() => window.location.hash.slice(1))
  const [stage, setStage] = useState<Stage>(
    token ? { kind: 'checking' } : { kind: 'refused', message: REFUSAL },
  )
  const [attempt, setAttempt] = useState(0)
  const [pin, setPin] = useState('')
  const [again, setAgain] = useState('')
  const [error, setError] = useState<string | null>(null)
  const [isSubmitting, setIsSubmitting] = useState(false)

  useEffect(() => {
    if (window.location.hash) {
      window.history.replaceState(window.history.state, '', window.location.pathname)
    }
  }, [])

  useEffect(() => {
    if (!token) return
    let live = true
    setStage({ kind: 'checking' })
    checkSetupLink(token).then(
      ({ displayName }) => {
        if (live) setStage({ kind: 'ready', displayName })
      },
      (caught: unknown) => {
        if (!live) return
        setStage(
          caught instanceof ApiError
            ? { kind: 'refused', message: refusalOf(caught) }
            : { kind: 'unreachable' },
        )
      },
    )
    return () => {
      live = false
    }
  }, [token, attempt])

  async function handleSubmit(event: FormEvent) {
    event.preventDefault()
    setError(null)
    if (pin !== again) {
      setError('The two PINs are not the same.')
      return
    }
    setIsSubmitting(true)
    try {
      const tokens = await completeSetup(token, pin)
      storeTokens(tokens.accessToken, tokens.refreshToken)
      await refresh()
      navigate('/welcome', { replace: true })
    } catch (caught) {
      if (caught instanceof ApiError && caught.status === 400) {
        setStage({ kind: 'refused', message: refusalOf(caught) })
        return
      }
      setError(refusalOf(caught))
      setPin('')
      setAgain('')
    } finally {
      setIsSubmitting(false)
    }
  }

  return (
    <main className="min-h-[100dvh] bg-background">
      <div className="flex items-center gap-3 border-b border-border px-6 py-6 sm:px-10">
        <BrandMark size={36} />
        <p className="font-display text-lg font-semibold leading-none text-foreground">The Real MCU</p>
      </div>
      <section className="mx-auto w-full max-w-md px-5 py-10 sm:px-0">
        {stage.kind === 'checking' || (stage.kind === 'ready' && isLoading) ? (
          <p role="status" className="flex items-center gap-2 text-sm text-muted-foreground">
            <Loader2 className="h-4 w-4 animate-spin" aria-hidden />
            Checking your link…
          </p>
        ) : stage.kind === 'refused' ? (
          <div role="alert">
            <h1 className="font-display text-3xl font-semibold text-foreground">This link doesn&rsquo;t work</h1>
            <p className="mt-3 text-sm leading-6 text-muted-foreground">{stage.message}</p>
            <p className="mt-6 text-sm">
              <Link to="/login" className="font-semibold text-primary underline-offset-4 hover:underline">
                Already set up? Sign in
              </Link>
            </p>
          </div>
        ) : stage.kind === 'unreachable' ? (
          <div role="alert">
            <h1 className="font-display text-3xl font-semibold text-foreground">No connection</h1>
            <p className="mt-3 text-sm leading-6 text-muted-foreground">{UNREACHABLE}</p>
            <Button type="button" className="mt-6" onClick={() => setAttempt((count) => count + 1)}>
              Try again
            </Button>
          </div>
        ) : profile ? (
          <div>
            <h1 className="font-display text-3xl font-semibold text-foreground">Sign out first</h1>
            <p className="mt-3 text-sm leading-6 text-muted-foreground">
              This link sets up {stage.displayName}&rsquo;s account, and {profile.displayName} is
              signed in on this device.
            </p>
            <Button type="button" className="mt-6" onClick={() => void signOut()}>
              Sign out and continue
            </Button>
          </div>
        ) : (
          <form onSubmit={handleSubmit} className="space-y-5">
            <div>
              <h1 className="font-display text-3xl font-semibold text-foreground">
                Welcome, {stage.displayName}
              </h1>
              <p className="mt-3 text-sm leading-6 text-muted-foreground">
                Choose a PIN. You&rsquo;ll sign in with your name, {stage.displayName}, and this PIN.
              </p>
            </div>
            {error && (
              <div id="setup-error" role="alert" className="rounded-lg border border-destructive/35 bg-destructive/10 px-4 py-3 text-sm leading-6 text-destructive">
                {error}
              </div>
            )}
            <PinField id="new-pin" label="Choose a PIN" value={pin} onChange={setPin} invalid={error !== null} />
            <PinField id="new-pin-again" label="Same PIN again" value={again} onChange={setAgain} invalid={error !== null} />
            <p className="field-hint">4 to 8 digits. Not an obvious one, like 1234.</p>
            <Button type="submit" size="lg" className="w-full" disabled={isSubmitting}>
              {isSubmitting ? (
                <>
                  <Loader2 className="animate-spin" aria-hidden />
                  Setting up…
                </>
              ) : (
                'Set my PIN'
              )}
            </Button>
          </form>
        )}
      </section>
    </main>
  )
}

function PinField({ id, label, value, onChange, invalid }: {
  id: string
  label: string
  value: string
  onChange: (value: string) => void
  invalid: boolean
}) {
  return (
    <div>
      <label htmlFor={id} className="field-label">{label}</label>
      <div className="relative">
        <KeyRound className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-muted-foreground" aria-hidden />
        <Input
          id={id}
          type="password"
          inputMode="numeric"
          pattern="[0-9]*"
          autoComplete="new-password"
          required
          minLength={4}
          maxLength={8}
          value={value}
          onChange={(event) => onChange(event.target.value.replace(/\D/g, ''))}
          aria-invalid={invalid ? true : undefined}
          aria-describedby={invalid ? 'setup-error' : undefined}
          className="pl-10 font-mono tracking-[0.25em]"
        />
      </div>
    </div>
  )
}
