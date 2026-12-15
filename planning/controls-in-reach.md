# Keep the next musical choice in reach

A player should see what will change, hear the result and stay near the controls. The Native Investment Studio participation pads pair a visible target with a native input. Its rack keeps the editor beside the part it changes. Here, one field still owns each value. The pads send its existing change event. A recall updates the visible selection without making another edit.

| Shape | Musical use | Decision |
| --- | --- | --- |
| Fixed caption | One available arrangement, model or play style | Show the value. Restore the picker when another choice appears. |
| Pad row | Choose drums, reply rhythm, contour, loop or the parts and sections to edit | Show every short choice. Native radio groups support arrow keys and give one tab stop per group. |
| Five circles on an arc | Transpose a loop by a few semitones | Tap a note or drag horizontally. Release commits one change. The full list stays available for distant keys. |
| Full circle of fifths | Explore harmonic relationships | Prototype separately. Adjacent keys here would mean a fifth instead of a semitone. |
| Fader with a number | Continuous changes to track level and stereo position | Keep the existing mixer sliders together. Test a narrow strip for the selected lane before showing all track controls. |
| Cassette and section strip | Choose a backing band or jump to a section | Keep the outline on the selected part and the playhead on the sounding part. |
| A rotating stack of voices | Compare ten sounds from the same note | Try a stationary center label with previous and next buttons. Check replay fatigue and discoverability before replacing the native picker. |

## Arrange the controls around a musical decision

Choose the song and section, identify the affected tracks, then choose the range. The next row offers instant variations and connected AI actions. The drop action appears for Band + reply. A/B previews and Keep belong beside the proposals. Put detailed per-track faders and the timing explanation one level deeper. Preserve the native list for long titles and an exact key jump.

On a wide screen the arc sits beside the full key list, mode and harmony. On a phone the arc gets a separate row. The gesture uses horizontal travel and leaves vertical scrolling and pinch zoom to the browser. Keep labels visible at narrow widths. Test keyboard use, large text, rotation, scroll cancellation and symbol legibility on a physical phone before release.

## Evidence and limits

[Apple’s segmented control guidance](https://developer.apple.com/design/human-interface-guidelines/segmented-controls) favors small groups of related choices. [WAI’s radio group guidance](https://www.w3.org/WAI/ARIA/apg/patterns/radio/) describes keyboard behavior. [Nielsen Norman Group on progressive disclosure](https://www.nngroup.com/articles/progressive-disclosure/) gives a rationale for keeping frequent choices visible and secondary controls nearby. These sources guide the design. The number of keys in the arc and the drag distance are studio experiments.

## Separate choices from actions in Free Play

A musician can change the length without starting the band. The three lengths share a joined row. The six sounds each have a profile and a name in a separate grid. Both groups use native radios so a keyboard player can tab into a group and move with the arrows. A check mark shows the selection even in grayscale. The rest has an independent checkbox.

A one-bar effect plays as soon as the clock can take it. Separate pads show which effect is queued and which one is playing. The model request has its own progress indicator, Cancel button and result. On phones, the style and length travel together to the request. On wide screens they sit below the call controls opposite the effects.

[Apple’s guidance](https://developer.apple.com/design/human-interface-guidelines/segmented-controls) distinguishes choosing a value from invoking a command. [Material’s segmented buttons](https://developer.android.com/develop/ui/compose/components/segmented-button) group short side-by-side choices. [W3C’s target size guidance](https://www.w3.org/WAI/WCAG22/Understanding/target-size-enhanced.html) informs our 44 CSS pixel target for these controls. [Use of color](https://www.w3.org/WAI/WCAG22/Understanding/use-of-color.html) informed the check marks.

Check the same selection after rotating a phone, tabbing away and returning. On a small screen, verify that changing length moves neither the play button nor the request and that a waiting model can be canceled in place.
