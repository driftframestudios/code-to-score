# Write for the musician at the controls

Start with what someone can do, then name the change they can hear. In Signal rack, “Press Play, then Add” tells a musician where to begin. “Listen for the chord to brighten as the queue grows” connects the sound to the data structure.

## What to keep on screen

| When | What the musician needs | How to check |
| --- | --- | --- |
| Finding a section | Match the link to the heading. Free Play, All instruments and AI Lab each have their own destination. | Start near the bottom. Tap once, then use Back and Forward. Look for the heading under the header. |
| Trying a musical idea | Name the gesture and what to listen for. Explain a term like *pickup* when the first example plays. | Follow the instruction once. Check the step against the score. |
| Choosing AI or rules | Lead with the result, such as a melody that answers the player’s notes. Name the provider on the button. Put the music settings it uses beside that button. Identify recorded answers and simulated timing where the examples play. | Open an offline copy, a local session and the hosted build. Check which choices appear before sending a request. |
| Waiting or editing | Say what is loading and whether the current loop keeps playing. Announce a result once. | Listen with the status updates enabled. Keep the playhead out of the announcement stream. |
| Recovering | State the allowed input or the action that recovers the current work. | Enter 17 bars. The field restores the previous length and states the 1 to 16 range. Block a recording, then retry. A hosted visitor can check their connection. A file user can restore the missing folder. |

## Name the result where the action happens

Use the same visible name in a control, its tutorial cue and the guide that sends a reader there. Explain the first unfamiliar term alongside its audible effect. For example, a pickup is a note just before the next bar.

Give a recorded replay, a browser rule and a live request their own verbs. When a model is listed, say what was found and how to test it. Say where the work lives after Keep, Save or Download. Put the affected part or section next to the action that changes it.

## What informed these choices

People often scan a page for the next meaningful heading. [Nielsen Norman Group’s early web reading study](https://www.nngroup.com/articles/how-users-read-on-the-web/) informed the short first lines. Its results describe that study’s participants. We still need musicians to tell us which cues they understand on first use.

[W3C guidance on headings and labels](https://www.w3.org/WAI/WCAG22/Understanding/headings-and-labels.html) asks for the topic or purpose. [GOV.UK’s button guidance](https://design-system.service.gov.uk/components/button/) favors the action itself. A direct “Add a transition” can sit beside a longer description of the two sections it creates.

[W3C status messages](https://www.w3.org/WAI/WCAG22/Understanding/status-messages.html) and [GOV.UK error messages](https://design-system.service.gov.uk/components/error-message/) guide recovery. Leave focus with the person editing, keep their valid work and give the next action. A deliberate navigation request moves focus to the requested section.

## Rehearse a jump

Use 44 CSS pixels as the tap target for the primary phone links, following [W3C’s enhanced target guidance](https://www.w3.org/WAI/WCAG22/Understanding/target-size-enhanced.html). Measure the sticky header after wrapping. [W3C guidance on obscured focus](https://www.w3.org/WAI/WCAG22/Understanding/focus-not-obscured-minimum.html) identifies fixed content as a risk for keyboard navigation.

The [browser rehearsal](../tools/first-edit.cjs) checks the visible destination after a small scroll. A changed address alone used to pass even when the animation stopped early. Also try a slow Free Play load, a repeated tap, a rotation and the floating record after editing the brief. Check the first Tab stop in Arrangement. Confirm on a phone when possible. Emulation covers the browser engine and layout, while a device also exercises the browser bars and touch momentum.
