import { Link } from 'react-router'

import { DIARY_DISCLOSURE } from '@/lib/access'

/**
 * The privacy policy — Batch T8b (`DECISIONS.md` #227, #245).
 *
 * **Public, because eBay links to it from its sign-in page** (the RuName's privacy policy
 * URL), where the person reading it is not signed in to this app. It says what "Connect
 * eBay" keeps and does, plainly, and nothing it does not do. Since AS5 (PV59-01, decision 1
 * of #452) it also says who sees a person's watch history: everyone using the app.
 */
export default function PrivacyPage() {
  return (
    <main className="mx-auto w-full max-w-2xl space-y-6 px-4 py-10 text-foreground sm:px-6">
      <header className="space-y-1">
        <p className="text-xs font-semibold uppercase tracking-wide text-muted-foreground">
          The Real MCU
        </p>
        <h1 className="font-display text-3xl font-semibold">Privacy</h1>
        <p className="text-sm text-muted-foreground">
          A private film-collection app for a few people. It is not open to sign-up.
        </p>
      </header>

      <section className="space-y-2" aria-labelledby="privacy-diary">
        <h2 id="privacy-diary" className="text-lg font-semibold">
          Your watch history
        </h2>
        <ul className="list-disc space-y-1.5 pl-5 text-sm leading-6">
          <li>
            {DIARY_DISCLOSURE} Your page shows the last ten entries in your diary, and Recent
            activity shows your newest watches.
          </li>
        </ul>
      </section>

      <section className="space-y-2" aria-labelledby="privacy-held">
        <h2 id="privacy-held" className="text-lg font-semibold">
          What the app keeps about you
        </h2>
        <ul className="list-disc space-y-1.5 pl-5 text-sm leading-6">
          <li>
            The name you sign in with, your access, and your PIN in a scrambled form that cannot be
            read back.
          </li>
          <li>
            Your watch history (each film, the day, your rating, whether it was a rewatch) and the
            diary questions about it; your Letterboxd username, if you gave one; the movie nights
            and cinema trips you join, the watchlists you are on, and the films you add and upvote
            on them.
          </li>
          <li>
            Your photo, if you add one; the notifications sent to you and the phones you turned
            them on for; your conversations with the assistant and what each cost; anything you
            send the admin.
          </li>
        </ul>
      </section>

      <section className="space-y-2" aria-labelledby="privacy-who">
        <h2 id="privacy-who" className="text-lg font-semibold">
          Who sees it
        </h2>
        <ul className="list-disc space-y-1.5 pl-5 text-sm leading-6">
          <li>
            Everyone using the app sees your watch history, as above. The people invited to a
            night or a trip see your replies to it.
          </li>
          <li>
            Only the people on a watchlist see it, its films and who upvoted them; the same goes
            for a movie night&rsquo;s list. You can leave a watchlist whenever you like: what you
            added stays for the others.
          </li>
          <li>Only you see your assistant conversations, your notifications and your phones.</li>
          <li>
            The admin sees your access, when you last signed in, and whether notifications reach
            your phone.
          </li>
        </ul>
      </section>

      <section className="space-y-2" aria-labelledby="privacy-where">
        <h2 id="privacy-where" className="text-lg font-semibold">
          Where it goes
        </h2>
        <ul className="list-disc space-y-1.5 pl-5 text-sm leading-6">
          <li>
            Questions you ask the assistant go to Anthropic, the company whose model answers them,
            with what it reads to answer: the collection, and your own watches. What Anthropic
            keeps of them is set by its own terms, not by this app.
          </li>
          <li>
            Every Sunday, and on the 1st of each month, the whole database is copied, encrypted so
            that only the admin&rsquo;s key opens it, and kept on GitHub, where the copies are
            listed on the app&rsquo;s public code repository. The newest 8 of them are kept, with up
            to 3 more the admin made by hand before a change, and none for more than 90 days.
          </li>
          <li>
            If the admin brought your Letterboxd history in by hand, the files from that are on the
            admin&rsquo;s computer. A list of the viewings written is kept so that it can be
            undone, and is deleted if you leave.
          </li>
          <li>
            The app runs on Railway and Vercel, with its database at Neon. It shows no adverts, and
            nothing about you goes anywhere not listed here.
          </li>
        </ul>
      </section>

      <section className="space-y-2" aria-labelledby="privacy-leaving">
        <h2 id="privacy-leaving" className="text-lg font-semibold">
          Leaving
        </h2>
        <ul className="list-disc space-y-1.5 pl-5 text-sm leading-6">
          <li>
            Ask the admin. They can pause you at once: you are signed out, sent nothing, and
            cannot sign in.
          </li>
          <li>
            Then &ldquo;Remove and erase&rdquo; deletes your account and what the app holds of you:
            your watch history and diary questions, notifications, phones, assistant
            conversations, photo, and your replies to nights and trips. A night or a trip you
            started goes with them. Shared records you touched, such as a disc you added, stay
            without your name.
          </li>
          <li>
            Messages already sent to other people (&ldquo;&hellip; invited you to the
            cinema&rdquo;) stay with them, and Anthropic&rsquo;s copy of your assistant questions
            is outside the app.
          </li>
          <li>
            Backup copies age out: a weekly copy made before you left still holds you until newer
            copies replace it. That is usually within two months, and 90 days at the latest.
          </li>
        </ul>
      </section>

      <section className="space-y-2" aria-labelledby="privacy-ebay">
        <h2 id="privacy-ebay" className="text-lg font-semibold">
          When you connect eBay
        </h2>
        <ul className="list-disc space-y-1.5 pl-5 text-sm leading-6">
          <li>You sign in on eBay&rsquo;s own page. This app never sees or stores your eBay password.</li>
          <li>
            The app keeps the sign-in eBay gives it (two tokens), encrypted, so it can read
            your watch list, your saved searches, what you are selling and what you sold in
            the last 60 days. It reads those lists from eBay when you open them, and does not
            keep them.
          </li>
          <li>Only you see your eBay lists in the app. Nobody else using it can.</li>
          <li>
            The app does not buy, bid, sell, message or change anything on eBay. It does not
            keep or show your buyers&rsquo; or sellers&rsquo; details.
          </li>
          <li>
            Your price alerts, if you set any from your lists, are kept until you remove them.
          </li>
        </ul>
      </section>

      <section className="space-y-2" aria-labelledby="privacy-ending">
        <h2 id="privacy-ending" className="text-lg font-semibold">
          Ending it
        </h2>
        <ul className="list-disc space-y-1.5 pl-5 text-sm leading-6">
          <li>Disconnect in the app&rsquo;s Settings, and the app deletes its copy of your eBay sign-in.</li>
          <li>
            If you remove the app&rsquo;s access in your eBay account, or close the account,
            the app deletes its copy the next time eBay refuses it.
          </li>
          <li>To ask about anything the app holds about you, ask the person who invited you.</li>
        </ul>
      </section>

      <p className="text-sm">
        <Link to="/" className="list-link font-medium text-primary underline-offset-2 hover:underline">
          Back to the app
        </Link>
      </p>
    </main>
  )
}
