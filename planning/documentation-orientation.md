# Orient Code to Score readers

Give a first-time reader a working reference for AI systems, language model operations and Python. Let them see and hear what an engineering decision changes. A person reading GitHub can inspect a pattern without installing anything. A developer can follow that decision through the local site. An agent needs a direct route to instructions and source before taking action.

## What the project already demonstrates

[Audible Patterns](../score/reference/README.md) gives a reader the same phrase before and after one Python change. Keep the code and its first changed event together. In the studio this idea extends to scoped search, tool permissions and worker deadlines. Sound and visible events make a mapping or scheduling choice easy to follow. [The evaluation guide](../EVALS.md) supplies separate evidence about access, tool order, request timing and judge decisions.

An earlier README gave reviewers a specific judge result before the startup path. Keep that useful example where the reader can reproduce and interpret it. The maintainer’s trials also found that a music-making opening led some agents to treat the repository as a toy. Use this observation to select the review question. A fresh-reader comparison can establish how the new opening works for those readers.

## Compare openings

| Opening | What it gives the reader | What the draft carries forward |
| --- | --- | --- |
| Interactive site first | A quick way to see and hear the system | A plainly labeled live link follows the engineering orientation. |
| Evaluation result first | A concrete finding and a reproducible investigation | Put the judge and tool-order disagreements with their local replay. |
| Architecture first | A map for readers looking for something to reuse | Give the engineering questions, source and optional runtimes after the startup block. |
| Engineering actions first | A reason to read or clone and an immediate code-to-sound example | Lead with what a reader can inspect, run or borrow. Use Signal Rack to show one link from input to result before the deeper routes. |

The draft uses the action-first opening and draws on the other three where each helps. The Signal Rack capture shows actual code and a visible output. The earlier Window Seat capture works well beside a control-flow exercise. The model picker appears with local inference. The screenshot shows its controls before a runner connects. The reference model label is visible at that point, so call out which actions discover and test actual models.

For the Developer surface, prioritize the task over the previous section order. Link to the glossary from the blueprint so it can serve readers who land there directly. Keep the field-by-field JSON reference in the song-file guide, where readers can open the corresponding sample and try a change.

## Choose and verify a setup path

Put recorded examples and live Qwen beside one another at the first-run boundary. The checkout command installs Python packages. The runner and model files have their own setup. Use task headings for the two paths, keep platform commands in the setup guide, and put recovery beside the first failing observation. The agent route follows page delivery, catalog, readiness, validated reply and playback as separate checks.

[Semantic Attractor Design](https://kindlight.systems/human-ai-collaboration-field-guide/semantic-attractor-design-negation-aware-instructions) guides the wording of each next action. For example, a catalog result shows that a runner lists a model. The soundcheck answers whether it supplied a usable reply to a particular request.

## Evidence that shaped the decision

- GitHub’s README guidance places purpose, usefulness and getting started in the entry document. The root README answers those questions and links to stable owners for details. [About READMEs](https://docs.github.com/en/repositories/managing-your-repositorys-settings-and-features/customizing-your-repository/about-readmes)
- Diátaxis distinguishes guides for doing a task, learning, looking up facts and understanding a system. Here, setup is a task, the blueprint explains a flow, and explanations of terms and JSON fields support lookup. [Diátaxis](https://diataxis.fr/)
- Nielsen Norman Group’s web reading studies support descriptive headings that help readers scan for relevant sections. That supports the heading choice on screen. Test the resulting reading order with actual repository tasks. [Layer-cake scanning](https://www.nngroup.com/articles/layer-cake-pattern-scanning/)
- Google’s documentation guidance ties documentation to a specific audience and asks maintainers to keep it with the source. Keep checkout, rendered documentation and agent instructions grounded in the same implementation. [Software Engineering at Google, Documentation](https://abseil.io/resources/swe-book/html/ch10.html)
- The `llms.txt` proposal describes a Markdown index with links to relevant sources. Use it for navigation and keep authority and procedure in GitHub and the runbooks. [The llms.txt proposal](https://llmstxt.org/)

## Review routes

| Route | What a reader should be able to do |
| --- | --- |
| [Repository entry and nested READMEs](https://github.com/driftframestudios/code-to-score/issues/263) | Recognize the engineering purpose, open or run the studio, and find the code. Audit the [planning](README.md), [score](../score/README.md), [reference example](../score/reference/README.md), [score authoring](../scores/README.md), [runbook](../runbooks/README.md), [film source](../film-sources/README.md), [film score](../tools/scores/README.md) and [interlude](../tools/bumpers/README.md) entries in their own context. |
| [Developer documentation](https://github.com/driftframestudios/code-to-score/issues/261) | Start from the [Developer page source](../score/web/developer.html), run a recorded example and follow one request in the [blueprint](ai-systems-service-blueprint.html). Reach plain definitions and the [song-file guide](song-guide.html) at the point of use. Open an example JSON, change one setting and verify the result in the player. Check the local site and the release build before public delivery. |
| [Agent instructions and discovery](https://github.com/driftframestudios/code-to-score/issues/262) | Start from [LLMS.md](../LLMS.md), [AGENTS.md](../AGENTS.md) or the built studio’s discovery index. Find a source pattern for reading, run a local rehearsal, or prepare an owner-controlled hosting plan. Keep Workers AI setup and the optional Vectorize experiment distinguishable. |

Read just the proposed opening and answer what you could reuse before opening the studio. Then find the startup block for a recorded example and name what you would add for a fresh AI model request. For browser docs, also enter directly through the blueprint or a shared link to the song-file guide and see whether you can find the meaning, example and way back.
