# Did the requested effect reach the next bar?

[Follow-up study with equivalent effect definitions](effect-study.md) · 40 fresh requests and paired Free Play controls

In Free Play, full Llama reached the next bar in 34 of 45 Chromium replays. Only six delivered the effect I asked for on that bar. The other 28 arrived promptly with a different effect. A timing dashboard alone would have counted all 34 as successes.

[Download the observations](response-study.csv) or run `python tools/response_study.py` from the root with Python 3.12. The [report](../tools/response_study.py) uses the standard library and runs offline. It recounts a completed experiment. The [eight-request exercise](../EVALS.md#compare-complete-drops) is a separate way to inspect the handler with fixtures.

## Compare the same request three ways

On December 15, 2026, I collected 40 synthetic requests from the two editors at [the tested revision](https://github.com/driftframestudios/code-to-score/commit/2eccb3ed19ddc8420926f2396e014aeb31eee267f27f6e6838c92fa8c2f3bc7d). I used different rhythms across three starting mixes and eleven arrangements. Each editor contributed 15 requests for a specific effect and five open requests. I set the targets before inference. The score measures the choice of effect only.

I ran three seeds per request. Each seed went through all three routes with the same input. I shuffled the starting order by request, rotated it across repeats and ran four groups concurrently. Each group tested its routes in sequence. The [local Worker handler](../tools/figure-study.mjs) made one live Workers AI call per attempt with a 15-second timeout. All 360 passed validation on the first attempt. The timer includes the API round trip and validation. The public relay, visitor allowance and browser were outside this measurement.

| Route | Free Play matches | Arrangement matches | Median | 95th percentile |
| --- | ---: | ---: | ---: | ---: |
| Llama 3.3 70B, full | 8/45 | 42/45 | 1,792 ms | 3,706 ms |
| Llama 3.3 70B, compact | 8/45 | 39/45 | 1,547 ms | 3,400 ms |
| Clef Flash | 45/45 | 45/45 | 271 ms | 514 ms |

Times use the nearest rank across all 120 attempts per route. Each route had 90 specific attempts and 30 open ones. Flash matched 40 more specific attempts than full Llama. The middle 95% of paired bootstrap differences ran from 33 to 48 extra matches. I resampled 15 whole requests per editor with replacement, keeping their repeats together. The script counts every possible sum using its frequency. The interval describes sensitivity to the selected briefs. They share presets, terminology and templates. A different group of users could ask quite different questions.

## Inspect the instructions before choosing a model

For F01 I asked to fade the drums early and leave the chords. The editor also supplied a style cue about two waves of rolling hats. On the first try full Llama chose Swell, compact Llama chose Echo and Flash chose Air, the effect that removes the rhythm. The target stayed outside the request.

Full Llama could choose four degrees separately. Compact Llama and Flash picked from the same eight phrases. The [decision adapter](../cloudflare/figure.mjs) explained what every effect does to Flash. The [instructions for Llama](../cloudflare/music.mjs) explained the six Arrangement figures. In Free Play Llama received effect labels. Several test requests used wording close to the descriptions. These results compare complete configurations. I repeated the comparison with the same descriptions on fresh paraphrases. The [follow-up](effect-study.md) kept the appended style cue fixed within each pair.

## Check the audio schedule

I replayed all 360 saved choices immediately in Chromium and WebKit, 720 checks. Odd request IDs used a 1,280-pixel viewport and even IDs a 390-pixel touch viewport in each engine. I checked the selected effect and inspected the scheduled stereo samples. Every Free Play replacement differed from the original bar. Every Arrangement preview produced a signal on the response track. The listener starts that preview, so it has a different timing requirement.

I replayed the 180 Free Play requests again in each engine. This time I held each response for its measured service duration. I triggered the request 40 ms after the player scheduled its second buffer. At 120 BPM in 4/4, the two-second bar left roughly 1.9 seconds after the scheduling guard. Three pages ran concurrently per engine. These are local replays under load, separate from the live calls and a physical device check.

| 45 specific attempts per route | Chromium, next bar | WebKit, next bar | Correct on next bar, Chromium | Correct on next bar, WebKit |
| --- | ---: | ---: | ---: | ---: |
| Full Llama | 34 | 33 | 6 | 6 |
| Compact Llama | 38 | 38 | 8 | 8 |
| Clef Flash | 45 | 45 | 45 | 45 |

In F14, repeat one, I replayed the same 1,811 ms wait. Chromium queued the reply in 1,870 ms and WebKit in 1,906 ms. WebKit used the following bar. The request called for Rewind. Both played Fake-out. Counting the right effect at the right time gives the same verdict in both browsers.

## Price the attempts and inspect variety

[Published token rates](https://developers.cloudflare.com/workers-ai/platform/pricing/) for the tested Llama model were $0.293 per million input tokens and $2.253 per million output tokens. Across 90 specific calls, full Llama used 48,063 input and 4,586 output tokens, about $0.0244. Compact used 26,433 and 3,872, about $0.0165. For the 45 specific Free Play calls alone, dividing their total token cost by successful next-bar matches gives $0.00186 for full and $0.00098 for compact. These are list-price estimates. Flash returned no token counts, so a cost comparison needs separate billing data.

Across ten open requests, Flash kept the same effect for all three seeds of each request. It varied the notes for all ten. Full Llama varied the effect for four and the notes for three. Compact varied the effect for seven and the notes for ten. The seed can change the options. To check what survived playback, I compared isolated response tracks. For A18, repeat one, Flash and full Llama proposed different third notes but produced identical samples on that track. The backing parts can still differ.

I prepared 120 pairs for blind comparison. Listener preference remains open. I kept the current routing while checking the instructions. A blind review can establish which versions people would keep.

## Read one row

- `brief` starts with F for Free Play or A for Arrangement. Pair rows on brief and repeat. The seed, meter and tempo describe the input. A blank requested effect marks an open request. The phrase number groups identical four-degree suggestions within one brief only.
- `ms` covers the handler. Blank token counts mean the provider omitted usage.
- Each browser’s `first_frame` comes from immediate replay at 48 kHz. In Free Play it’s the first stereo sample frame that differs from the original. In Arrangement it’s the first signal on the isolated response track. The amplitude threshold is 0.000001.
- The other browser columns describe timed Free Play replay. Bar 1 is the next bar. Checked and cue times measure milliseconds from the press to the browser observing validation and scheduling. Window is time available on the audio clock after the 90 ms guard. Margin is time from scheduling to the selected bar. The clocks and rounding differ. Use the scheduled bar and changed buffer to judge delivery.
