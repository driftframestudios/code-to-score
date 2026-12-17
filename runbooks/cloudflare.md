# Deploy your own Code to Score studio

Start with a local build. A musician who wants to play or edit music can stop there. A musician who wants visitors to use AI in a browser can publish the studio and its Worker together under their own Cloudflare account.

## Give your coding agent this request

> Prepare my own Cloudflare deployment from this checkout. Start with a dry run and keep inference at zero. Use an ignored configuration beside the generated site. Show me the revision, target Worker name, public files, bindings and daily allowance. I’ll handle sign-in in my browser. Keep authentication details on this computer. Use only the account, publication scope and AI allowance I authorize. Leave DNS and existing services alone. After publication, verify a transfer from Window Seat and report what you actually tested.

## 1. Identify the task

| The musician wants | Run at the repository root |
| --- | --- |
| Play on this computer | `uv run --locked python -m score.home`, then open `rehearsals/index.html`. |
| Use an installed model | Follow the local model section of `README.md`. [Choose a local runner](../docs/local-models.md) in Free Play. |
| Prepare a GoDaddy upload | Follow `docs/delivery.md` and use the ordinary Node ZIP for rules and recorded examples. |
| Connect a Node site to Workers AI | Follow [the split deployment](../docs/cloudflare.md#serve-the-players-from-godaddy). Verify the exact `/api/*` route and the existing Node homepage. Keep the account settings and output local. |
| Offer AI to visitors | Continue below. The browser plays the instruments. A Worker checks the brief and rhythm and asks Workers AI to choose musical settings. |

Confirm whether the musician wants a dry run, a new public installation or an update to an existing Worker. Reuse approval already given for that scope. A clone contains the source project's Worker name. Choose a name for the musician's account before using any command that can publish.

## 2. Build and check the score

Use Git, uv, Python 3.12 and the [latest Node 22.x patch](../docs/development.md#choose-node-for-the-developer-tools). See [setup instructions](../docs/setup.md) for platform setup. Run each command from the repository root. Use a clean, reviewed checkout and a fresh output directory. Keep previous builds and personal configurations intact. Follow the [release audit](../docs/delivery.md#scan-a-release-for-secrets) and stop before deployment if the scan fails. Report the affected scope and keep findings private.

```sh
git status --short
git rev-parse HEAD
uv run --locked python -B -m unittest discover -s tests -p test_freeplay.py -v
uv run --locked python -B -m score.cloud_music
node --test cloudflare/*.test.mjs
uv run --locked python -m score.delivery --cloudflare --release --output rehearsals/cloud
```

If Git reports edits, run the release build from a clean checkout of the intended revision. The tests use scripted choices. The delivery command builds a matching catalog and site. Check that `rehearsals/cloud/site/release.json` names the intended revision.

## 3. Isolate the installation

Copy `cloudflare/wrangler.jsonc` to `rehearsals/cloud/wrangler.jsonc` for the first installation. Keep it beside the `site` folder, outside the upload. Keep the tracked configuration unchanged. Set these fields in the copy.

| Field | Personal setting |
| --- | --- |
| `name` | A Worker name the account owner has chosen. Check that it is unused for a new installation. |
| `main` | `../../cloudflare/index.mjs` |
| `assets.directory` | `./site` |
| `ratelimits[].namespace_id` | Give each binding a distinct unused positive integer written as a string. Preserve existing namespaces during upgrades. [Bindings with the same namespace share counters in one account](https://developers.cloudflare.com/workers/runtime-apis/bindings/rate-limit/). |
| `vars.DAILY_CALLS` | Start with `"0"` to keep inference paused. Set the owner's chosen daily call cap before enabling AI. |

Preserve the AI, ASSETS, PACE, VISITOR_PACE, STATUS_PACE and BUDGET bindings and the DailyBudget migration. Confirm that `workers_dev` is enabled and that the personal configuration has no custom routes. `DAILY_CALLS` is public configuration. Keep credentials out of `vars` and the generated site. Check that Git ignores the copy and that the dry run lists the expected assets and daily limit.

```sh
git check-ignore -v rehearsals/cloud/wrangler.jsonc
npx --yes wrangler@4.173.1 deploy --dry-run -c rehearsals/cloud/wrangler.jsonc
git status --short
```

A dry run checks packaging. It leaves the account and AI allowance untouched. Report the result here if the request ends at preparation.

## 4. Connect the owner's account

Ask the owner to run the following checks in their own terminal. Check for inherited Cloudflare authentication variables and local environment files by name only. A shell with another account's token can use a different identity than the browser. Use a clean shell for the intended login.

```sh
npx --yes wrangler@4.173.1 whoami
```

If authentication is missing or the session lacks Worker script or Workers AI access, the owner can sign in with [Wrangler OAuth](https://developers.cloudflare.com/workers/wrangler/commands/general/). The owner reviews the permissions in the browser. This studio used the following scopes. On a supported system, `--use-keyring` keeps the login in the operating system’s credential store.

```sh
npx --yes wrangler@4.173.1 login --use-keyring --scopes account:read user:read workers:write workers_scripts:write ai:write
npx --yes wrangler@4.173.1 whoami
```

Keep OAuth links, codes, keys, tokens, full account IDs and raw sign-in output out of chat, Git and workflow logs. If the machine uses several accounts, have the owner select the intended account locally with [CLOUDFLARE_ACCOUNT_ID](https://developers.cloudflare.com/workers/wrangler/system-environment-variables/). Verify the account and target together. The [Workers AI binding](https://developers.cloudflare.com/workers-ai/configuration/bindings/) handles inference access. The application needs no API key in its source or browser files.

```sh
npx --yes wrangler@4.173.1 deployments list -c rehearsals/cloud/wrangler.jsonc
```

For a first installation, verify the name is unused in the selected dashboard. A permission error leaves the target unresolved. For an update, match the existing Worker, record the last good version and retain the quota binding, namespace and migration history. A new Worker starts a separate allowance.

## 5. Publish within the agreed limits

Confirm the intended public address, revision and daily allowance. A comparison reserves two calls. Each other new AI decision takes one. The daily counter resets at midnight UTC. Failed calls can still count. The cap limits calls, while [Cloudflare measures inference in Neurons](https://developers.cloudflare.com/workers-ai/platform/pricing/). Even [Wrangler development with a remote binding](https://developers.cloudflare.com/workers-ai/configuration/bindings/) can consume the account's allowance. A local preview has its own counter.

After changing the cap, repeat the dry run. Confirm the assets directory contains only the generated site. With approval for that deployment, run the following command.

```sh
npx --yes wrangler@4.173.1 deploy -c rehearsals/cloud/wrangler.jsonc
```

Open the reported address. Compare `/release.json` with the reviewed revision. Open Window Seat, choose the floating record and send the plucks to Free Play. Listen to the original and a rule-based reply. Return to the instrument and reopen the mix.

For an authorized live AI check, use one synthetic brief and confirm the selected musical settings return. Use Free Play for this check. Verify that only the brief, lead palette and occupied steps leave the browser in the musical request. Stop after the agreed number of calls. With a zero cap, verify playback and report inference as paused.

## 6. Hand back the result

Report the public URL, checked revision, cap, calls exercised and any untested path. Keep the previous version available for [rollback](https://developers.cloudflare.com/workers/configuration/versions-and-deployments/rollbacks/). To pause new inference, set the personal cap to zero and redeploy the same Worker with approval. For a later update, use a fresh release folder at the same depth. Carry forward the personal settings and check them against the latest tracked bindings and migrations.

A custom domain is a separate change. Once the owner supplies it, bind the approved hostname to the existing Worker and use the matching HTTPS root for `--origin` when rebuilding link previews. Recheck the player and the AI request on that origin. Browser saves belong to the origin where the musician made them.

## Set up the signed relay

Choose this route when the browser and Node share the public studio address and Node sends AI requests to a dedicated Worker hostname. Check which server receives the request first. If Cloudflare already handles the site's `/api/*` route directly, use the [direct deployment](../docs/cloudflare.md#serve-the-players-from-godaddy).

For upgrades, keep the current `PACE` namespace at six generation requests per minute. Add `VISITOR_PACE` at six and `STATUS_PACE` at 60, each with its own namespace and 60-second period. Preserve the live daily cap. Deploy the Worker first. It accepts the old signed requests and the new signatures that include a browser identifier. A missing status binding leaves availability unknown. A missing visitor binding stops new signed generation requests before reservation.

Check a signed availability POST with body `{}` on the studio site, then upload the matching Node ZIP. [Verify cache reuse and recovery](../docs/cloudflare.md#check-availability-across-instruments). Use the previous signed ZIP before rolling the Worker back to a version that understands only the old signature. Keep cookies, identifiers and signatures out of shared diagnostics.

1. Confirm the account, zone, target Worker, quota and approved public names with the operator. Use the existing budget binding and migrations for an upgrade. Keep the deployment configuration in its ignored folder.
2. Set `vars.STUDIO_ORIGIN` to the HTTPS studio origin and `vars.RELAY_ORIGIN` to its HTTPS `api.` subdomain. Omit trailing slashes. Add `{"pattern":"api.studio.example","custom_domain":true}` to `routes` using the real API hostname. If the Worker serves assets too, set `assets.run_worker_first` to `true` so the API hostname always passes through the Worker. Preserve other active routes.
3. For a new relay set both `workers_dev` and `preview_urls` to `false`. When an older Node release still calls the Worker’s default address, keep `workers_dev` enabled temporarily and set `vars.LEGACY_RELAY_ORIGIN` to that exact HTTPS origin during the transition. Keep preview URLs disabled. Retain `"observability": { "enabled": true, "redact_query_string": true }` in every deployment copy. Verify the live setting after deployment.
4. Dry-run the config. Deploy the signature check with the matching origins before switching Node. Ask the operator to generate 32 random bytes, encode them as 64 lowercase hex characters and save the result in a password manager. Use Wrangler’s interactive `secret put STUDIO_RELAY_KEY --config <config>` prompt and the Node host’s environment settings for the same value. Keep secrets separate from public `vars`, command arguments, browser assets, ZIPs and chat.
5. Send an unsigned JSON POST to `/api/compose` on the API hostname using the studio Origin header and an empty JSON object. Expect 403. The API root should return 404. Test the signed ZIP from a clean extraction, then follow [the host check](../docs/cloudflare.md#when-the-node-host-receives-the-api-request). Match the time, route, hostname and status of the reply in Workers Logs. Share only that evidence.
6. Once the new host passes, keep a working signed ZIP for rollback. Remove `LEGACY_RELAY_ORIGIN`, set `workers_dev` and `preview_urls` to `false` and deploy that configuration. Retire the old assets binding only when the Worker serves API traffic alone. Verify the old endpoint is unavailable, the unsigned request still fails and the public studio can still play a reply. Restore the signed ZIP for a Node rollback. An older ZIP that targets the retired hostname would need that hostname restored too.
