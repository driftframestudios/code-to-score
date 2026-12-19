# Run Code to Score with Cloudflare Workers AI

[Prepare a personal Worker](../runbooks/cloudflare.md) to run the studio in your own account. Start with a local build and dry run, then verify the account, public address and usage allowance with its owner. Read on to see which data each request sends.

Tap a rhythm and describe the sound you want. Choose **Ask Cloudflare AI** to hear backing chords, a beat and a reply to your notes. You can edit the result or choose **Restore previous mix**. In **Write a piece**, select the AI option and choose **Preview with Cloudflare AI** to try a new rhythm before keeping it.

Cloudflare uses the settings for the action you choose. If you describe the music, it uses those words too. Try “Add a rising melody over a slow beat.” **Quick mix** in Free Play works in the browser, even after the studio uses its daily AI allowance.

| Room | What the studio sends for this choice | What the model can choose |
| --- | --- | --- |
| Free Play | Brief with optional key, style and voice hints, palette family and occupied steps | Harmony, direction, groove and a reply rhythm |
| Free Play drop | Mix, key, mode, progression, reply settings, drum switch and seed | Four relative notes, rhythm, playing style, lead, transition and arrival sound |
| Arrangement | Free Play inputs plus tape ID or loop, intent, style, section length, tempo, meter and variation seed | Groove, lead, melodic contour, transition, arrival and chord color |
| Arrangement drop | The same section with transition intent | The six choices above plus four relative notes and a length of 1, 2 or 4 bars |
| Evals Lab | The same Free Play inputs for each trial | One Free Play reply per trial |
| Duet | Instructions, pad positions, timing and reply settings | Repeat, mirror, rise or fall |
| Write a piece | Brief, section limits, chords, parts, locks and optional reference | One rhythm per section |
| Voicing | Chord, register, revision and approved source identifiers and digests | A single available arpeggio |
| Listening | Whether to exclude the pickup | One source for each of two takes |

The Worker adds the relevant choices from a catalog built by Python. A short selection travels back. The browser plays the instruments, checks which request still owns the preview and keeps the original. When you bring in a part with the floating record, the request describes the rhythm as numbered steps. Your device plays the original sound.

**Ask Cloudflare AI for a drop** uses the same signed compose route. The player sends `song.intent` set to `drop`. The Worker adds the eight voiced chords and reply steps from the Python catalog. It narrows the transition choices when drums are silent. Both servers check all nine fields. The browser develops one reply over one, two or four bars. The six styles, optional rest and Repeat run locally. Earlier players keep their six-field transition requests. Update the catalog and Worker before the player.

A tape ID selects the current Arrangement catalog. The Worker checks that ID before reserving a call. A request from an older player omits the ID and gets the original six fields and choices. The player fits the notes to each chord, schedules the pickup and stores the kept figure. A new preview or a saved take can play offline.

The current Worker uses Llama for the hosted choices. The [Clef and Vectorize trials](../planning/listen-before-routing.md#what-the-trials-changed) informed the offline transition comparisons and the choice to keep phrase search local. The [five recorded comparisons](../EVALS.md#replay-the-five-films) run locally with the existing dependencies.

## Explore vector search separately

The shipped Worker uses Workers AI for generation. Phrase retrieval stays local. If you need a shared vector index, start with the [recorded Vectorize comparison](../planning/listen-before-routing.md#what-the-trials-changed) and the [local search baseline](../score/ranking.md). Compare the same permitted corpus and exact queries. Check which matched phrases reach the caller, how rank changes and what an access revocation does to the next lookup.

For an owner-approved experiment, follow [Cloudflare’s Vectorize guide](https://developers.cloudflare.com/vectorize/get-started/intro/). Use a separately named index and a matching embedding model. Attach the index as its own Worker binding, choose synthetic inputs first and document how the host enforces source permissions before a match can reach a model. Review the tradeoff before changing the shipped search path.

## Run the checks

Use the [setup instructions](setup.md) for Python and uv. Use the [latest Node 22.x patch](development.md#choose-node-for-the-developer-tools) for the Worker tests. Run these commands at the repository root.

```sh
uv run --locked python -B -m unittest discover -s tests -p test_freeplay.py -v
uv run --locked python -B -m score.cloud_music
node --test cloudflare/*.test.mjs
```

These checks use fixed choices and SQLite. Try changing the call mask in the example in `score/cloud_music.py` from `0b01001001` to `0b11001001`. The last occupied step takes 7 out of the offbeat reply. Restore the example before building.

## Ship the site and arranger together

For your own installation, follow the [personal Cloudflare runbook](../runbooks/cloudflare.md). It keeps the Worker name, rate limit and daily allowance separate from the original installation.

Build from a clean checkout into a fresh output directory. Review the [release audit prerequisites](delivery.md#scan-a-release-for-secrets) for the local BetterLeaks check. The dry run checks the package against `cloudflare/wrangler.jsonc`, which reads `rehearsals/cloud/site`. For an installation you manage, keep its Worker name and migration history.

```sh
uv run --locked python -m score.delivery --release --cloudflare --output rehearsals/cloud
npx --yes wrangler@4.173.1 deploy --dry-run -c cloudflare/wrangler.jsonc
```

The delivery command regenerates the catalog and builds the public players, readings and sound banks. Add `--origin` with the approved HTTPS root for absolute link previews. The ordinary offline and Node releases use their own build and have no remote model path.

For a deployment you manage, confirm the account with `npx --yes wrangler@4.173.1 whoami`, then check the Worker name, Workers AI access, rate-limit namespace and daily cap. Run `wrangler login` if the account needs fresh authorization. Use Wrangler’s own login store. The Worker uses a platform binding. Browser files, build materials and pull request jobs need no API key.

After review and approval, deploy the Worker with the same checkout and assets.

```sh
npx --yes wrangler@4.173.1 deploy -c cloudflare/wrangler.jsonc
```

Check `/release.json` against the reviewed commit. Open Free Play at the root and confirm that the record opens a second player inside an instrument. Ask for one arrangement, listen to its first answer and restore the previous mix. A comparison takes two model calls. Confirm that a missing sound returns 404. Keep a previous [Worker version for rollback](https://developers.cloudflare.com/workers/configuration/versions-and-deployments/rollbacks/) and its matching assets. Keep the quota database and its binding intact across releases.

## Serve the players from GoDaddy

Use this setup when a Node host already serves your pages. The browser sends requests to its own HTTPS origin. Cloudflare intercepts just `/api/*` using a [Worker route](https://developers.cloudflare.com/workers/configuration/routing/routes/). The Node host keeps the home page, instruments, docs and samples. A [Worker Custom Domain](https://developers.cloudflare.com/workers/configuration/routing/custom-domains/) would give the whole hostname to the Worker.

1. Check that the hostname serves the studio over HTTPS and its DNS record is proxied through Cloudflare. Choose one hostname for both pages and calls. Prepare your [own Worker configuration](../runbooks/cloudflare.md) with the correct account, name, rate limit and daily allowance.
2. Replace the sample origin below. Build in a clean checkout. The command writes the hosted players, matching Worker catalog, upload ZIP, checksum and a route for review. Keep the installation settings outside Git.

```sh
node --version
npm ci --prefix tools/compact --include=dev --ignore-scripts
uv run --locked python -m score.delivery --release --node-with-cloudflare --origin https://studio.example --output rehearsals/node-ai
```

3. In your ignored Wrangler config, set `routes` to an array containing the exact pattern in `worker-route.txt`. Preserve other routes you manage. For a dedicated API Worker omit `assets` and set `workers_dev` and `preview_urls` to false. For a transition from a full-site Worker, keep its assets and existing address through verification. Preserve the same Worker, Durable Object and daily allowance. Review the bindings in a dry run before publishing.
4. Check the route before uploading. A GET to `/api/compose` should return 405 with a JSON error. A GET to `/release.json` should still show the Node host's revision. Upload **studio-node-ai.zip** using the [Node instructions](delivery.md#upload-one-reviewed-build-to-godaddy). Node needs only the platform port. All inference and budgeting run on Cloudflare.
5. Check the new revision. In Free Play, ask for a short arrangement and check that the POST to `/api/compose` returns a musical answer. Listen and restore. The other rooms use `/api/duet`, `/api/arrange`, `/api/voicing` and `/api/compare`. Choose **Quick mix** to keep playing if the API is unavailable.

For a verified direct route with no relay, retire the old site by removing the assets binding and setting [`workers_dev` to false](https://developers.cloudflare.com/workers/configuration/routing/workers-dev/) in the same config. Redeploy and repeat the checks. For rollback, upload the prior Node ZIP and restore the matching Worker version and route settings. Keep the quota store.

### When the Node host receives the API request

Use a signed relay when your hosting provider sends the site’s API traffic to Node. The browser calls `/api/compose` on the studio. Node signs the musical request and sends it to `https://api.studio.example` over HTTPS. Only the two servers need the signing key.

1. Follow [Set up the signed relay](../runbooks/cloudflare.md#set-up-the-signed-relay). Keep the current address available until its replacement works on the host. A GET returning 405 can come from either server.
2. Set `STUDIO_RELAY_KEY` in the Node host’s environment. Use the same 64 lowercase hex characters you saved as a Worker secret. Keep the value in those two settings and your password manager.
3. Replace the example addresses with your studio and its `api` subdomain. Build the archive and upload `studio-node-ai.zip`.

```sh
node --version
npm ci --prefix tools/compact --include=dev --ignore-scripts
uv run --locked python -m score.delivery --release --node-with-cloudflare --origin https://studio.example --worker-origin https://api.studio.example --output rehearsals/relay
```

4. Confirm the revision at `/release.json`. In Free Play, send one synthetic rhythm, play the reply, then restore the original. Confirm that the matching Worker invocation reached the API hostname. A 503 can mean the Node host needs the key or outbound HTTPS. The rule-based instruments remain available during recovery.

Node sends each generation request once. The Worker checks the origin, destination, exact body and timestamp. A signed request has a 30-second window on either side of the Worker's clock. The daily counter stores the nonce until expiry to prevent a second reservation.

On the first generation request the signed relay issues a random, signed browser cookie for ten minutes. The host restricts it to HTTPS, the same site and HTTP access. Node derives a separate short-lived identifier and signs it with the request. Browser cookies and incoming address headers stay on the host. The identifier helps pace requests across relay addresses. It grants zero permissions. New sessions, browsers that decline cookies and older signed relays all share the same relay ceiling.

## Control the allowance

The default budget admits 100 model calls per UTC day across the studio. One [SQLite-backed Durable Object](https://developers.cloudflare.com/durable-objects/api/sqlite-storage-api/) stores the day and count. One transaction reserves both calls for a two-arranger comparison. A live drop uses one call. Repeat runs locally. For song directions, one call gives the browser a starting point for three alternatives. Evals Lab reserves each live trial separately, up to three per run. Replaying the recorded transitions costs zero calls. If one place remains, a musician can still ask for a single reply. Failed or cancelled requests after reservation count toward the limit. A provider may finish an already dispatched call. Set `DAILY_CALLS` to `"0"` and redeploy to pause new inference while keeping the players available.

The Worker [paces requests at each Cloudflare location](https://developers.cloudflare.com/workers/runtime-apis/bindings/rate-limit/). The minute limits are approximate. People sharing a relay still share its ceiling. For a private class, restrict the entire host with access controls.

| Operation | Limit per minute | What happens next |
| --- | --- | --- |
| Check availability | 60 per connecting address | A failed check leaves the AI action available. Checking spends zero model calls. |
| Request music through the signed relay | Six per browser identifier and six per relay address | Both checks must pass before the Worker can reserve calls. |
| Request music on a direct Worker or older relay | Six per connecting address | The Worker checks the same daily budget. |

### Check availability across instruments

The Node process shares one pending check across visitors. It keeps only the public state and expiry. A tab can reuse the remaining time across rooms. Both expire within 15 seconds or at midnight UTC, whichever comes first. A generation request clears the cached reading. The Worker decides each request against the current allowance.

In the browser network panel, inspect the POST to `/api/availability`. A relay response reports the remaining lifetime in `X-Studio-Fresh-Ms`. A second room in the same tab can skip the POST altogether. Use `Server-Timing` to distinguish a relay hit from a Worker read. A relay hit reports only relay time.

| Signal | How to continue |
| --- | --- |
| `rate` on a generation request | Wait for the suggested retry time. The Worker recommends 60 seconds. Choose when to send another request. |
| `temporary` or a lost connection | Keep editing. Check connectivity or try again later. A request may already have used a call. |
| `single` | One call remains. Ask for a single reply or compare recordings. |
| `daily` | Continue with Quick mix or a recording. The studio checks again at midnight UTC. |

Cloudflare [prices inference in Neurons](https://developers.cloudflare.com/workers-ai/platform/pricing/). The model, input length and output length affect cost. A count of requests limits activity. It cannot guarantee a total bill for the account. Check the dashboard for inference, Worker and storage usage. Even [local Wrangler previews](https://developers.cloudflare.com/workers-ai/configuration/bindings/) with the AI binding consume real inference outside the production counter.

## Why this design

The browser already owns the performance and the undo history. A single same-origin POST per action avoids sending note-by-note events or opening a session for every player. A shared live room would need a separate owner for ordered edits, reconnects and participant access. A room-scoped Durable Object with hibernating WebSockets would fit that use.

The Worker admits up to 2,048 bytes, checks the request against the score, then asks [Llama 3.3 70B](https://developers.cloudflare.com/workers-ai/models/llama-3.3-70b-instruct-fp8-fast/) for at most 96 output tokens. It checks every returned field and value because [JSON mode](https://developers.cloudflare.com/workers-ai/features/json-mode/) can still fail. The model has no tool access. A timeout, unsupported value or provider failure leaves the previous music available. The Worker returns a short error code. The browser supplies the recovery text.

The Worker uses the AI binding directly. The application keeps briefs and model replies out of its logs. [Workers Logs](https://developers.cloudflare.com/workers/observability/logs/workers-logs/) records invocation metadata, which can include a client IP address and request headers. The deployment configuration enables observability and redacts the query string. Restrict log access and share only the status and route needed to diagnose a failure. Review [Cloudflare’s data usage](https://developers.cloudflare.com/workers-ai/platform/data-usage/) before entering a brief. Adding AI Gateway later would require a separate decision about [logging and retention](https://developers.cloudflare.com/ai-gateway/observability/logging/), cache boundaries and how retries count toward the allowance. Hosting the site and API together keeps the same browser requests valid on a future custom domain.
