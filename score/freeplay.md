# Free Play

Build a call and hear a second part answer it over eight bars of chords, bass and drums.

From the [repository root](../README.md), run `python -m score.freeplay` and open the printed address. Keep `freeplay-bank.js` beside `freeplay.html`. **Play** loads the instruments on the first press. **Pause** holds the position, **Stop** returns to bar one and **Loop** repeats the 16-second arrangement.

For a live model, start [the local studio](../docs/local-models.md). Open **Local AI studio** to test one reply. With two saved models you can compare the same brief, try a quick reply while the second model arranges the backing, or choose separate parts.

To compare ideas with an external client, [share the musical settings in your Free Play link](stdio.md#try-another-free-play-arrangement). Open the proposed link in a second tab to keep the original handy.

## Bring a part from an instrument

Open the studio and choose an instrument. Make a change you can hear, then open the floating record. The part label names the passage you’ll bring. A long tape supplies the selected passage, up to 30 seconds. If you start with a blank score, add a note first.

- **Original, then reply** plays the selected passage at its own speed before the eight-bar arrangement. Both channels keep the note order, chords, effects and instrument settings. Edit the original in its instrument.
- **Rhythm only** uses the guide at 120 BPM. The new arrangement supplies the pitches and instruments. **Tap by ear** lets you start with an empty guide.
- The eight pads mark where the reply can play. Choose a guide source where available. Otherwise the guide groups attacks into eight equal intervals. If all eight sound, it starts with alternate steps so the reply has room.

Choose **Open in Free Play**, then **Play**. The first reply uses rules. You choose whether to ask AI for a different arrangement. The original audio stays in this tab.

**Back to instrument** pauses Free Play. Open the record again and choose **Return to my mix** to continue, or **Replace mix in Free Play** to bring a fresh take. Each instrument remembers the last 32 guide drafts while the page stays open. Reloading clears the takes and drafts. A shared arrangement link carries settings for the new music only.

## Hear the gaps

1. Turn off **Chords**, **Bass** and **Drums**. Tap the numbered steps to write your call. Each step lasts an eighth note. Leave at least one step for the answer.
2. Choose **Ripple** for a reply in every gap. Switch off **Hear call** to isolate the answer. Listen for its first attack to move when you add a note to the call.
3. Keep the notes and switch from **Halo** to **Velvet**. The fingerpicked string gives way to a soft electric key. Glass, Acid, Afterglow and Plain play the same pitches with different attacks and releases.

The controls show your next edit. The two displays follow the sounding bar. **Queued** means the edit will enter on the next available downbeat.

## Choose the arranger

**Use rules** reads keywords in your brief on this device. Try “space” for a half-time groove with a single reply or “drive” for a house beat with a busier answer. Change the harmony, arpeggio, groove or reply rhythm directly to hear another combination.

In the [local studio](../README.md), **Ask local AI** sends your brief, palette and call to the local arranger. Python supplies the chord voicings, available replies and instruments. The model picks four settings from the same menus you can edit. You keep the lead sound and the rhythm you played.

In the [Cloudflare studio](../docs/cloudflare.md), **Ask Cloudflare AI** sends your brief, palette and call to Workers AI. A part from another instrument supplies its eight-step guide. The original recording stays in the browser.

Keep listening while the request runs. Cancel it, change a step or start a new request to withdraw the old one. A timeout or invalid reply leaves the loop intact. **Restore arrangement** brings back the preceding settings until your next manual edit.

## How the call sets the rhythm

[Python](freeplay.py) represents an eight-step call with one bit per step. For each playable call, it prepares three replies. Space takes the last gap. Offbeats uses free offbeats, falling back to the first gap when you already play them all. Ripple uses every gap.

[The player](web/freeplay.js) looks up that rhythm and plays it through the chord positions from [Turnaround](arpeggio.py). The arpeggio carries across bar lines, so even a single reply per bar can climb or descend. The [shared transport](web/transport.js) schedules both parts and the band on one audio clock. A note can ring across the next attack.
## Play the drawings

Use the arrows beside **Your view** to see a different picture with your current rhythm. **Use this rhythm** takes the first audible variation of that film study and maps its onsets onto eight equal steps. Simultaneous attacks share a step. A full grid leaves its final step for the reply. Your harmony and lead sound supply the pitches.

**Follow the reply** switches the answer drawing at the downbeat. Ripple traces an arpeggio. Space brings up the cassette. Offbeats selects a drum, speaker, chord or instrument view from the groove and palette. You can choose either display independently. Each drawing follows the written part, including during a solo. A drum drawing can show a melodic rhythm.
## Send a mix

Copy the studio address after an edit. **Full view** on Home opens the same mix on its own. A file-based studio can use the link in the player. Send the part starting with `freeplay.html?` to a collaborator with a separate copy. They can open that path on their local server.

For example, `freeplay.html?palette=Halo&call=036&reply=Ripple&camera=duet&display=auto` places the call on pads 1, 4 and 7. The link uses zero-based steps. The player reads the musical choices and mutes, then waits for Play. A link never submits a brief or runs inference.

Home accepts `#free-play`, `#compare` and `#rooms`. For the second retrieval example, open `index.html?lesson=ranking&take=1#compare`. The address updates as you change the comparison or filter the instrument list. Back and Forward move between sections and keep your current musical edits.
