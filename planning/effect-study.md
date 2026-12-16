# How much did the effect descriptions help?

When I asked for the drums to fade away before a chord, compact Llama chose the wrong effect all three times. I paired each request with a version that included a sentence about each available effect. It chose Air, the effect that leaves the chord exposed, all three times.

[Check the observations](effect-study.csv) · [Inspect the request adapter](../tools/effect-study.mjs) · [Compare the first study](response-study.md)

## Repeat the analysis offline

From the repository root, use Python 3.12 to recount the observations and Node 24 to check which instructions each model receives. Both commands use local files.

```sh
python tools/response_study.py --definitions
node --test cloudflare/study.test.mjs
```

The [Python report](../tools/response_study.py) groups all three repeats of a request together. Run it without the flag to read the first study. The [fixture check](../cloudflare/study.test.mjs) includes a muted drum track. It checks that the description list contains only effects the player can use.

## Hold the request fixed

The [first comparison](response-study.md) gave Clef Flash definitions of the Free Play effects. Llama got their labels. On December 15, 2026, I wrote 40 fresh synthetic requests and used 40 new rhythms. This time I supplied the same effect definitions to each configuration and kept a second copy of every Free Play Llama request with labels alone.

Each editor supplied 15 specific requests and five open ones. I recorded the target effects before calling the models. Three seeds per request gave 120 inputs to each configuration. For Free Play I sent another 60 inputs per Llama format as paired controls. All 480 calls passed validation on the first attempt.

| Configuration | Free Play | Arrangement | Both editors | Median | 95th percentile |
| --- | ---: | ---: | ---: | ---: | ---: |
| Full Llama 3.3 70B | 12/45 | 33/45 | 45/90 | 1,715 ms | 3,022 ms |
| Compact Llama 3.3 70B | 30/45 | 27/45 | 57/90 | 1,458 ms | 2,999 ms |
| Clef Flash | 39/45 | 42/45 | 81/90 | 260 ms | 549 ms |

The cells count the specified effect. Timing uses the nearest rank across all 120 attempts per configuration, including open requests. I ran the [Worker handler](../tools/figure-study.mjs) locally with live Cloudflare Workers AI calls, four groups at a time. I rotated the order of the three primary configurations within each request and alternated which Llama prompt came first within each pair. Each call had a 15-second limit. The clock covers dispatch through validation, including the API round trip. The public relay and browser ran outside that measurement.

## Count both gains and regressions

| Same 45 Free Play inputs | Labels alone | Definitions | Gained | Lost | Net change | Middle 95% of resampled differences |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Full Llama | 7 | 12 | 12 | 7 | +5 | −4 to +14 |
| Compact Llama | 13 | 30 | 20 | 3 | +17 | +6 to +27 |

Full Llama lost every match it made with labels alone. The five extra matches in the total hide that turnover. Compact Llama also regressed on three attempts. It chose Echo on each of those attempts. I’d keep examples of both gains and losses in a regression set and use new requests for the next comparison.

I resampled 15 requests with replacement within each editor, keeping all three repeats and all configurations together. The Python script counts the frequency of each possible paired difference. Across both editors, Flash matched 24 more attempts than compact Llama, with a 95% interval of 12 to 36. The difference against full Llama was 36, with an interval of 23 to 49. These ranges describe sensitivity to the choice of requests. The inputs share three starting mixes, eleven arrangements and a limited vocabulary.

## Read what went to each model

I used the [same text that explains each option to Flash](../cloudflare/figure.mjs) to describe the seven available Free Play effects to Llama. The [Arrangement prompt](../cloudflare/music.mjs) already explained its six figures. I checked that each definition appeared once. The study adapter changes only the outgoing research request. The deployed service keeps its existing instructions.

Full Llama picked four degrees independently. Compact Llama and Flash saw the same eight phrases per input. The seed changes the offered phrases. Flash scores options using criteria. Llama returns fields under a JSON schema. The comparison measures these complete configurations. Only the paired Free Play calls varied the definitions while holding the model and response format fixed.

The editor adds the selected style and playback settings to the request. I kept those cues identical within each pair. The intended answer stayed in the scoring file. On inspection, three appended cues contained the target label. Excluding those three requests in a follow-up check left compact Llama at 9 versus 24 matches out of 36. A fresh study could vary the style cue independently.

## Check the scheduled result

I replayed every choice immediately in Chromium and WebKit. All 600 Free Play replays changed the scheduled stereo samples. All 360 Arrangement previews produced a signal in the response track. The listener starts an Arrangement preview, so I applied the next-bar test only to Free Play.

I repeated the 300 Free Play decisions in each engine with their recorded service waits. Each engine ran three pages at once. Odd request IDs used a 1,280-pixel window and even IDs used a 390-pixel touch viewport. At 120 BPM each bar lasted two seconds. The request started 40 ms after scheduling the second buffer. The 90 ms guard left about 1.9 seconds to queue a change.

| 45 specific attempts per row | Chromium, next bar | WebKit, next bar | Chromium, correct on next bar | WebKit, correct on next bar |
| --- | ---: | ---: | ---: | ---: |
| Full Llama, labels | 38 | 38 | 5 | 5 |
| Full Llama, definitions | 36 | 34 | 8 | 8 |
| Compact Llama, labels | 42 | 42 | 12 | 12 |
| Compact Llama, definitions | 40 | 39 | 27 | 26 |
| Flash, definitions | 45 | 45 | 39 | 39 |

F14, repeat three, accounts for the difference between 27 and 26. Compact Llama with definitions chose Air in 1,828 ms. Chromium queued it in 1,893 ms with 1,902 ms available. WebKit queued it in 1,908 ms with 1,905 ms available. The scheduled change moved to the following bar. These were local replays under load. The three milliseconds describe one run.

Flash missed both requests to double the time between backbeats on all three tries. In F03, repeat one, compact Llama with definitions got that change right. Its response took 3,926 ms. Both browsers played it on the third bar after the request. Flash also missed all three tries at A11, a descending passage in groups of three. Both Llama formats missed it too. I’d test whether the editor can express those requests directly as timing constraints and compare that result with a model’s interpretation.

## Compare cost and variation

Each definition list added 91 input tokens. For the 45 specific requests, compact Llama’s estimated cost rose from $0.00786 to $0.00903. Cost per correct effect fell from $0.000605 to $0.000301. Full Llama’s equivalent cost per correct effect fell from $0.001605 to $0.001028. These estimates use the [study’s token prices](response-study.md#price-the-attempts-and-inspect-variety) and include misses. Flash returned no token counts. The report prices timely matches separately.

On ten open requests Flash varied the notes on all ten and repeated the same effect on each request. Compact Llama varied the notes on ten and the effect on seven. Full Llama varied the notes on six and the effect on eight. A change in the proposed notes can disappear when the player adjusts them to fit the chords. Listener preference remains open.

The [column guide](response-study.md#read-one-row) applies to this file too. The order column records dispatch order across the four concurrent groups. Within this study, pair rows by brief and repeat. The same brief ID in the earlier study refers to a different request.
