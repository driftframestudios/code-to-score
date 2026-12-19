"""Visitor copy for instrument cards, examples, and their engineering applications."""

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class InstrumentTopic:
    card: str
    intro: str
    concept: str
    comparison: str
    application: str
    reference: tuple[str, str]


TOPICS = {
    "glyphs": InstrumentTopic(
        card="Write a beat with emoji. One score drives the sound, the spinning record and a cue sheet for a film.",
        intro="Tap an emoji or paste a sequence. Each symbol gets one beat, including a rest.",
        concept="Unicode grapheme clusters and event scheduling",
        comparison=(
            "The flaming heart combines several Unicode code points. The player reads it as one symbol. "
            "At 120 beats per minute, each beat spans 24,000 samples at 48 kHz and 12 frames at 24 fps."
        ),
        application=(
            "A caption editor keeps a combined character together when the cursor moves. "
            "A film editor uses the same time stamps as the audio engine to cut on a beat."
        ),
        reference=("How Unicode defines grapheme boundaries", "https://www.unicode.org/reports/tr29/"),
    ),
    "listening": InstrumentTopic(
        card="Compare two replies over the same guitar and hear what happens when the search leaves a phrase out.",
        intro="Press Play with Pickup selected and listen for the pluck just before the next bar. Select Remove bar 57 from search and listen for the gap.",
        concept="Search and ranking",
        comparison="The reply can draw only from the phrases the search returns. Compare how the same request sounds with and without bar 57 in that set.",
        application=(
            "A parts catalog can filter for components approved for a machine before it ranks by similarity. "
            "In support search, the same step can limit results to articles for the customer’s version. "
            "Ranking orders the available choices, so the filter changes what a later step can recommend."
        ),
        reference=("How Elasticsearch filters candidates during search", "https://www.elastic.co/docs/reference/query-languages/query-dsl/query-dsl-knn-query"),
    ),
    "phase": InstrumentTopic(
        card="Play repeating notes against a steady beat and hear where they meet again.",
        intro="Press Play, then change Note spacing or Meter. Listen for when the repeating notes and the beat line up again.",
        concept="Shared cycles and exact time",
        comparison="Python finds the first tick shared by the note group, the pulse and the bar. It converts each absolute boundary to samples before measuring the bar length.",
        application=(
            "A subtitle pipeline lines up captions and video frames that use different clocks. "
            "It can convert each timestamp from a fraction of a second into the target time base. "
            "Converting absolute boundaries avoids accumulating a rounding error at every frame."
        ),
        reference=("How FFmpeg rescales timestamps between time bases", "https://ffmpeg.org/doxygen/trunk/group__lavu__math.html"),
    ),
    "voicing": InstrumentTopic(
        card="Play two chords and hear what stays steady when the reply keeps notes they share.",
        intro="Play the chord change and compare Nearest motif with Local rule. Tap a note in the second bar to see where it came from.",
        concept="Ranking and tracing a result to its source",
        comparison="The local rule keeps shared pitches and moves the others as little as possible. The motif search ranks available patterns. Follow a pluck to see which source produced it.",
        application=(
            "A maintenance portal can rank replacement parts by fit while keeping the supplier entry that supports each match. "
            "A technician can inspect the original specification before accepting a substitute. "
            "The rank helps them choose what to inspect, and the source helps them verify it."
        ),
        reference=("How W3C PROV represents sources and derivations", "https://www.w3.org/TR/prov-o/"),
    ),
    "interlock": InstrumentTopic(
        card="Give two players one queue and hear how taking turns changes the notes that make it in time.",
        intro="Play the loop and switch between Round robin and Earliest deadline first. Listen for which schedule gives the guitar its first note in bar two.",
        concept="Scheduling competing work",
        comparison="Round robin gives each voice a turn. Earliest deadline first serves the next due request. Both schedules receive the same simulated arrivals.",
        application=(
            "A stream processor can rotate among clients when its goal is to share service fairly. "
            "A time-sensitive job may need service before work that arrived earlier. "
            "Linux pairs deadline order with a budget for processor time, so one task can get a timely turn while other work keeps running."
        ),
        reference=("How Linux schedules work with deadlines", "https://www.kernel.org/doc/html/latest/scheduler/sched-deadline.html"),
    ),
    "stream": InstrumentTopic(
        card="Hear the keys join note by note, then compare what happens when they wait for the whole phrase.",
        intro="Play the guitar and switch between Stream and Batch. Listen for the first key to join and follow how split pieces of data become a complete note.",
        concept="Streaming and batching",
        comparison="Both modes receive the same recorded notes. Stream schedules a complete note as soon as it can. Batch waits for the full phrase.",
        application=(
            "A delivery tracker can show a new scan as soon as the scanner’s event arrives. "
            "A reconciliation job can wait for a complete file before comparing totals. "
            "The tracker’s reader still waits for each full event before it updates the display."
        ),
        reference=("How server-sent events deliver complete messages", "https://developer.mozilla.org/en-US/docs/Web/API/Server-sent_events/Using_server-sent_events"),
    ),
    "arpeggio": InstrumentTopic(
        card="Play a chord note by note and hear how a rest changes what the wheel plays next.",
        intro="Play the wheel and use Second step to compare holding the index during a rest with skipping it. Listen for which note comes next.",
        concept="Iterator state",
        comparison="The iterator remembers its current position. Holding it during a rest and advancing it during a rest produce different next notes.",
        application=(
            "A reporting job can fetch rows in batches from a database cursor. "
            "Each fetch continues from the stored position during that run. "
            "Opening a new cursor starts a new pass, much like resetting the wheel."
        ),
        reference=("How PostgreSQL opens and uses a cursor", "https://www.postgresql.org/docs/current/sql-declare.html"),
    ),
    "modulation": InstrumentTopic(
        card="Add work to a queue and hear the chord brighten as the queue fills.",
        intro="Press Play, then add and take away items. Listen for the chord to brighten or darken, then reverse how queue length changes the sound.",
        concept="Using queue depth as a signal",
        comparison="The rack measures the number of pending items and maps that value to the filter. Reversing the mapping reverses what a fuller queue sounds like.",
        application=(
            "An order-processing service can watch how many messages are waiting per worker. "
            "When that backlog grows, a scaling policy can add workers before the wait grows further. "
            "The same measurement drives a change in the rack, where you can hear it directly."
        ),
        reference=("How AWS scales workers from queue backlog", "https://docs.aws.amazon.com/autoscaling/ec2/userguide/as-using-sqs-queue.html"),
    ),
    "relay": InstrumentTopic(
        card="Make two voices wait for each other, then retry an edit and hear why the roll only plays once.",
        intro="Choose Retry an edit, then Lose receipt and Retry S1. Listen for the same snare roll when the retry returns the receipt.",
        concept="Coordinating work and retrying safely",
        comparison="The join waits for the voices it needs. A retry with the same edit identity returns the result of the earlier edit, leaving one roll in the take.",
        application=(
            "A checkout may submit a payment successfully and lose the reply on the way back. "
            "The client can retry with the same operation key so the payment service can return the earlier result. "
            "The snare edit gives you an audible version of that one-effect rule."
        ),
        reference=("How Stripe recognizes a retried operation", "https://docs.stripe.com/api/idempotent_requests"),
    ),
    "atlas": InstrumentTopic(
        card="Play notes in different orders and trace each one back through a list, tree or graph.",
        intro="Choose a Python operation and play the result. Pick a note to see which source it came from and where the operation put it.",
        concept="Traversing data and keeping source identity",
        comparison="Breadth-first traversal visits the neighboring nodes before moving farther out. The result keeps each event’s source identity even as the play order changes.",
        application=(
            "When a data job fails, an operations team can follow its dependency graph to the reports that use it. "
            "A breadth-first search checks direct dependents before reports farther downstream. "
            "Keeping node identities lets the team see why each report appears in the result."
        ),
        reference=("How Neo4j visits neighbors with breadth-first search", "https://neo4j.com/docs/graph-data-science/current/algorithms/bfs/"),
    ),
    "windows": InstrumentTopic(
        card="Slide a frame over the tape and hear the ending a search can skip when it takes bigger steps.",
        intro="Press Play and move the frame across the bar line. Under Stride in notes, choose 4 and then 2 to see which search finds the ending.",
        concept="Chunking and overlap",
        comparison="The frame can start at every note or skip positions. A stride of four skips the exact ending that starts at position six.",
        application=(
            "A search index can split a long service manual into passages. "
            "If a warning starts at the end of one passage and finishes in the next, overlapping them keeps the whole warning together in a result. "
            "Overlap takes more index space in exchange for covering boundaries."
        ),
        reference=("How Azure AI Search splits documents with overlap", "https://learn.microsoft.com/en-us/azure/search/vector-search-how-to-chunk-documents"),
    ),
    "tapes": InstrumentTopic(
        card="Play a film study, change a Python choice, and listen for which notes move when the phrase repeats.",
        intro="Pick a study and press Play. Change the Python choice or select another Film cut, then listen again to hear what changed.",
        concept="Comparing a change against a baseline",
        comparison="With Study loop as the backing, each choice starts the editable phrase again from the first beat. Keep the same study and Film cut to hear what the Python choice changes.",
        application=(
            "A document team can render the same order confirmation before and after changing its template. "
            "A fixed order, browser and viewport make it easier to locate an unintended change in the address or totals layout. "
            "A deliberate layout change gets reviewed with the new baseline."
        ),
        reference=("How Playwright compares rendered output with a baseline", "https://playwright.dev/docs/test-snapshots"),
    ),
    "families": InstrumentTopic(
        card="Build two versions of a chord and hear what changes when the studios share a sound setting.",
        intro="Play the two studios. Select Share attack on copy, then choose Copy A to B. Change B’s attack and listen for what changes in A too.",
        concept="Factories, copies and shared settings",
        comparison="The same factory makes both studios. A copy can share a nested attack setting, so an edit to that setting can reach both studios.",
        application=(
            "A dashboard factory can start every workspace from the same chart preset. "
            "If a copied preset shares its nested axis settings, editing one workspace can change another. "
            "An independent copy gives each editor its own settings while the factory keeps the starting shape consistent."
        ),
        reference=("How Python copies nested objects", "https://docs.python.org/3.12/library/copy.html"),
    ),
    "routing": InstrumentTopic(
        card="Send the same fill to one instrument or several and hear how each route changes it.",
        intro="Play the fill and switch among Chain, Observer and Mediator. Listen for the bass alone, the doubled fill or a pad moved up an octave.",
        concept="Routing and distributing events",
        comparison="A chain can hand the note to one handler. Observers can each receive the note. A mediator can decide which register each instrument plays.",
        application=(
            "A parcel scan can reach both a tracking page and a warehouse dashboard. "
            "A subscription can filter which scan types it needs. "
            "A separate dispatch workflow can choose one available worker when exactly one person needs to act."
        ),
        reference=("How Amazon SNS filters messages for each subscriber", "https://docs.aws.amazon.com/sns/latest/dg/sns-message-filtering.html"),
    ),
    "patchbay": InstrumentTopic(
        card="Swap the gate and delay and listen for whether the last echo makes it through.",
        intro="Audition the replies and swap the order of the gate and delay. Listen after the phrase ends to hear which arrangement cuts the echoes short.",
        concept="Wrapping behavior and choosing its order",
        comparison="Delay adds copies of a note. A gate around that delay can cut off the copies after the phrase ends. Delay around a gate can repeat notes that the gate already let through.",
        application=(
            "In a web service, middleware wraps the next handler. "
            "A timing layer outside a cache sees both cache hits and trips to the service. "
            "A timing layer inside the cache sees the work on a miss. The same layers report different things in the other order."
        ),
        reference=("How ASP.NET Core composes middleware in order", "https://learn.microsoft.com/en-us/aspnet/core/fundamentals/middleware/"),
    ),
    "afterglow": InstrumentTopic(
        card="Play through the songs, mute a part, and hear how repeating notes and drum patterns shape the mix.",
        intro="Choose a song and play it. Turn off a part to hear what it contributed, then compare the original sound with the sound you shape.",
        concept="Sequencing and mixing timed parts",
        comparison="The Encore pluck visits chord notes one at a time. Muting it leaves the other parts on the same clock, so you can hear what that layer adds.",
        application=(
            "An operations dashboard can put request volume, errors and response time on the same timeline. "
            "Turning off a series helps an engineer inspect what remains at the same moment. "
            "Each series retains its identity even while the display lines them up."
        ),
        reference=("How Grafana displays and separates time series", "https://grafana.com/docs/grafana/latest/visualizations/panels-visualizations/visualizations/time-series/"),
    ),
    "duet": InstrumentTopic(
        card="Tap a rhythm and compare a reply that fills a gap with one that plays alongside you.",
        intro="Tap steps in the Call row, choose Make an echo, then audition the reply. Compare In the gap with Alongside to hear where the reply fits.",
        concept="Cancelling work and keeping the current choice",
        comparison="Changing the key cancels a pending reply for the earlier key. The backing can keep playing while the new turn is prepared.",
        application=(
            "In a parts search box, typing a new query can cancel a slow request for the earlier one. "
            "The page can also check that an arriving response belongs to the current query before showing it. "
            "That check keeps a late answer out of the results even when cancellation comes too late."
        ),
        reference=("How browsers cancel requests with AbortController", "https://developer.mozilla.org/en-US/docs/Web/API/AbortController"),
    ),
    "decisions": InstrumentTopic(
        card="Listen for a missing pluck and work out whether it came from the source rhythm or the rule.",
        intro="Choose B · Your variation. Change Source for B or switch between Second if and Use elif to hear why the guitar and pluck play together or apart.",
        concept="Tracing inputs and branching decisions",
        comparison="A rest can come from the selected source or from a rule that gives the guitar priority. Checking the source and the branch separately identifies which one removed a pluck.",
        application=(
            "In an insurance intake workflow, an application can be routed away from a review queue because a document was missing or because another rule sent it to a different team. "
            "Keeping the submitted fields and the chosen branch lets a reviewer trace which decision actually changed the route."
        ),
        reference=("How Python evaluates if and elif branches", "https://docs.python.org/3.12/tutorial/controlflow.html#if-statements"),
    ),
    "patterns": InstrumentTopic(
        card="Build a reply from a guitar phrase and hear how changing the order or pitch of one part affects the loop.",
        intro="Pick a guitar phrase and choose an operation for the reply. Try Visitor to move the reply’s pitch while the guitar stays in place.",
        concept="Transforming selected parts and ordering events",
        comparison="A Visitor operation can transpose the reply without changing the input phrase. When queued events have the same priority, the order they entered breaks the tie.",
        application=(
            "A shipping report can walk through item, parcel and order records and add a customs field only where it belongs. "
            "A separate preparation queue can order reports by urgency and keep arrival order when two are equally urgent. "
            "The transformation decides what a record says. The queue decides when it runs."
        ),
        reference=("How Python breaks priority queue ties", "https://docs.python.org/3.12/library/heapq.html#priority-queue-implementation-notes"),
    ),
    "soundscapes": InstrumentTopic(
        card="Change a passage in a complete song and take the edit back to the same version of the tape.",
        intro="Pick a tape, select a passage, and change notes in the answer. Loop that passage to hear the edit over the rest of the song.",
        concept="Checking the version and shape of an edit",
        comparison="Saved edits carry the tape, edition and note positions. The player checks those fields before it applies an edit to the open tape.",
        application=(
            "A field inspection app can keep edits while a device is offline. "
            "On reconnect it can check the checklist revision before applying those edits. "
            "If the checklist changed while the device was away, the editor can reconcile the old and new records first."
        ),
        reference=("How HTTP If-Match checks a version before updating", "https://www.rfc-editor.org/rfc/rfc9110.html#name-if-match"),
    ),
    "sketch": InstrumentTopic(
        card="Shape a piece from a brief and hear how a new reply fits around the tracks you protect.",
        intro="Choose a musical direction, then protect a track before making a preview. Compare the new rhythm with the kept take and decide what to use.",
        concept="Scoping a proposed change",
        comparison="A locked track keeps its notes as you preview other changes. You can hear the proposal in context before deciding whether to keep it.",
        application=(
            "A procurement tool can offer to rewrite delivery notes while leaving quantities and prices with the reviewer. "
            "An API can describe a proposed update by the exact fields it touches and check those fields before applying it. "
            "The preview lets a person see the consequence before saving."
        ),
        reference=("How JSON Patch names the paths an update touches", "https://www.rfc-editor.org/rfc/rfc6902.html"),
    ),
    "studio": InstrumentTopic(
        card="Move a rhythm over the guitar and hear what happens when two parts meet on the same beat.",
        intro="Rotate the plucks until they meet the guitar. In the Python view, switch between if and elif to hear whether both parts play at their shared steps.",
        concept="Independent checks and first-match rules",
        comparison="Two if checks can play both parts at one step. With elif, a guitar match takes the step before the pluck check runs.",
        application=(
            "An equipment monitor can record both a low battery and a missed check-in using independent checks. "
            "The same dashboard might use a first-match rule to display one primary warning. "
            "Keeping the recording decision and the display decision separate preserves both observations."
        ),
        reference=("How Python chooses a branch in an if statement", "https://docs.python.org/3.12/tutorial/controlflow.html#if-statements"),
    ),
    "selector": InstrumentTopic(
        card="Play the same notes oldest first or newest first and hear how the order changes the phrase.",
        intro="Play a motif, then switch between Queue and Stack. Listen for the first note in each version and follow what happens when the reader meets a rest.",
        concept="Queues and stacks",
        comparison="The queue reads from the oldest end and the stack from the newest. A rest leaves both ends of the double-ended queue in place.",
        application=(
            "A support desk can give the oldest waiting task the next turn. "
            "The agent’s Undo command uses the opposite order by reversing the newest edit first. "
            "A double-ended queue supports access at both ends. The caller chooses which order makes sense."
        ),
        reference=("How Python’s deque works at both ends", "https://docs.python.org/3.12/library/collections.html#collections.deque"),
    ),
    "rack": InstrumentTopic(
        card="Shape a glass echo and compare your draft with the dry sound or the take you kept.",
        intro="Play a tape and raise the Glass delay to hear its echo. Compare Draft, Plain and Kept, then decide whether to keep the new setting for that tape.",
        concept="Drafts, accepted changes and rollback",
        comparison="An echo can stay in the draft until you keep it. Undo Keep returns to the earlier accepted setting for that tape.",
        application=(
            "A platform team can review a change to an application’s container image before rolling it out. "
            "Kubernetes records a Deployment revision when its Pod template changes, so the team can restore the earlier template if the rollout has trouble. "
            "The rack gives the same draft, keep and restore choices on one tape."
        ),
        reference=("How Kubernetes keeps revisions for a rollback", "https://kubernetes.io/docs/concepts/workloads/controllers/deployment/#rolling-back-a-deployment"),
    ),
    "seven": InstrumentTopic(
        card="Move the last pluck earlier in a seven-step bar and hear when the playback clock can take the edit.",
        intro="Play the seven-step loop and move the last pluck one eighth earlier. Try the edit again near the bar line and listen for when it enters.",
        concept="Buffering work before a deadline",
        comparison="The player prepares the next bar ahead of time. If an edit arrives after that bar is committed, the change waits for the following bar.",
        application=(
            "A live caption renderer can prepare the words for the next video frame ahead of display. "
            "An edit that arrives after the frame is ready can appear on the next frame. "
            "Preparing work early keeps playback steady and creates a cutoff for late changes."
        ),
        reference=("How browser audio schedules notes ahead of playback", "https://web.dev/articles/audio-scheduling"),
    ),
    "queue": InstrumentTopic(
        card="Send a note to a full queue and hear the difference between waiting and dropping it.",
        intro="Replay Wait and Drop newest with the same incoming notes. Listen for whether the last note gets a turn or leaves a rest.",
        concept="Backpressure when a queue fills",
        comparison="Wait gives a pending note a chance when a slot opens. Drop newest leaves the existing queue in place and turns the extra arrival into a rest.",
        application=(
            "An operational dashboard can drop a new sample when a short-lived display buffer is full. "
            "An audit feed may need to slow the producer or persist events for later processing. "
            "The choice depends on whether losing an arrival is acceptable for the work."
        ),
        reference=("How Reactive Streams defines backpressure for bounded queues", "https://www.reactive-streams.org/"),
    ),
    "lesson": InstrumentTopic(
        card="Hear a melody repeat early when its editor removes a note from the player’s list.",
        intro="Compare the shared list with the editor’s own list. Follow the removed note and listen for where the melody returns to its start.",
        concept="Shared references and mutation",
        comparison="When the editor and player share one list, removing the last note shortens the player’s own loop. An independent list gives the editor somewhere else to make that change.",
        application=(
            "A customer-service console can show an accepted task list while an agent edits a draft. "
            "If both views hold the same list object, deleting a draft task also removes it from the accepted view. "
            "An independent draft protects the accepted sequence until the agent saves."
        ),
        reference=("How Python assignment and copy treat shared objects", "https://docs.python.org/3.12/library/copy.html"),
    ),
}


# Three published addresses differ from the module names used by standalone players.
def room_topic(room: str) -> InstrumentTopic:
    module = {"window-seat": "studio", "one-space-left": "queue", "one-note-early": "lesson"}
    return TOPICS[module.get(room, room)]


TOUR = (
    "Film tour",
    "Follow six Python decisions from a tap to a full arrangement. Compare film scenes to hear which notes change when the code changes.",
)
FREE_PLAY = (
    "Tap a rhythm, hear a reply and turn the loop into a song. "
    "Layer an arpeggio over the answer, arrange sections and save the song as JSON."
)


def room_description(room: str) -> str:
    """Describe the same musical choice in link previews and script-free players."""
    if room == "freeplay":
        return FREE_PLAY
    if room == "tour":
        return TOUR[1]
    topic = room_topic(room)
    return f"{topic.card} {topic.comparison}"
