import http from 'node:http'
import { API_ORIGIN } from '../harness/env.ts'
import { expect, test } from '../support/test.ts'
import { completeCalls } from '../support/world.ts'

const HEALTH = `${API_ORIGIN}/api/v1/health`

/** A GET as Playwright's route.fetch sends it: a keep-alive agent with no idle limit of its own. */
function get(agent: http.Agent): Promise<{ status: number; reused: boolean }> {
  return new Promise((resolve, reject) => {
    const request = http.get(HEALTH, { agent }, (response) => {
      response.resume()
      response.on('end', () => resolve({ status: response.statusCode ?? 0, reused: request.reusedSocket }))
    })
    request.on('error', reject)
  })
}

// DECISIONS.md #404. The harness's own requests to the API come from Node clients that keep an
// idle connection to use again and, unlike a browser, do not send a request again when it meets
// a connection the server has just closed. With uvicorn's default, which closes a connection
// after five idle seconds, such a request failed with ECONNRESET at random. The harness's API now
// never closes an idle connection during a run; this case holds it to that. Its subject is an
// idle spell, so it is the one case here that waits for a time.
test("the harness's API keeps an idle connection open while a case's process is blocked", async ({ db }) => {
  const agent = new http.Agent({ keepAlive: true, maxSockets: 1 })
  try {
    expect(await get(agent)).toEqual({ status: 200, reused: false })
    expect(await (await fetch(HEALTH)).text()).toContain('"status":"ok"')
    // A db call blocks this process while Python runs, so neither client can see the server close
    // a connection before it has already sent the next request on it. This one outlasts five seconds.
    db.scalar('SELECT pg_sleep(6)::text')
    const [viaAgent, viaFetch] = await Promise.all([
      get(agent),
      fetch(HEALTH).then(async (response) => (await response.text(), response.status)),
    ])
    expect(viaAgent).toEqual({ status: 200, reused: true })
    expect(viaFetch).toBe(200)
  } finally {
    agent.destroy()
  }
})

// The fake world appends its log a line at a time from another process, so a case that reads it
// mid-append sees half of the last line. That half is the next read's, never a parse error: main's
// run on 12 Dec failed in the leak check on one, mid-string.
test("a half-written last line of the fake world's log waits for the next read", () => {
  const first = '{"kind": "call", "host": "api.themoviedb.org", "path": "/3/movie/1", "t": 1}\n'
  const second = '{"kind": "unfaked", "host": "example.org", "path": "/", "t": 2}\n'
  expect(completeCalls('')).toEqual([])
  expect(completeCalls(second.slice(0, 20))).toEqual([])
  expect(completeCalls(first + second.slice(0, 30)).map((c) => c.t)).toEqual([1])
  expect(completeCalls(first + second).map((c) => c.kind)).toEqual(['call', 'unfaked'])
})
