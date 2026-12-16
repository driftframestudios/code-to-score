# /// script
# requires-python = ">=3.12,<3.13"
# dependencies = [
#   "httpx==0.29.0",
#   "langchain-core==1.9.4",
#   "langchain-ollama==1.2.0",
#   "langsmith==0.16.12",
#   "numpy==2.5.5",
#   "ollama==0.6.5",
#   "pydantic==2.14.4",
# ]
# ///
"""Find a rhythm elsewhere on Window Seat and audition it on bars 9–10."""

import argparse
import asyncio
import sqlite3
from collections.abc import Mapping
from contextlib import closing
from functools import lru_cache
from pathlib import Path
from threading import Lock
from time import monotonic
from typing import Literal

from langchain_core.documents import Document
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.retrievers import BaseRetriever
from langchain_core.runnables import RunnableLambda
from langsmith import tracing_context
from pydantic import BaseModel, ConfigDict, Field, ValidationError

from score.arrangement import window_seat
from score.briefs import BRIEFS, EXAMPLES, SOURCES
from score.entry import run_sync
from score.export import publish
from score.inference.models import configured
from score.inference.protocol import Problem, Refusal, ReplyError
from score.inference.replies import read_object
from score.local_ollama import Lane, Unavailable
from score.reference.duet import GUITAR
from score.window_seat import rhythm

REVIEW_SECONDS = 45

# A cold LangChain batch can start several retrieval threads at once.
_catalog_lock = Lock()


@lru_cache(maxsize=1)
def _ranked_phrases(sources, topics):
    """Keep the ranked rows for the current six-bar catalog across retrievals."""
    with closing(sqlite3.connect(":memory:")) as db:
        db.execute("CREATE VIRTUAL TABLE phrases USING fts5(tags)")
        db.executemany("INSERT INTO phrases(rowid,tags) VALUES (?,?)", sources)
        query = (
            "SELECT rowid, tags FROM phrases WHERE phrases MATCH ? "
            "ORDER BY bm25(phrases), rowid LIMIT 2"
        )
        return {topic: tuple(db.execute(query, (topic,))) for topic in topics}


class Phrases(BaseRetriever):
    """Both bars match push. BM25 ranks the shorter tag list first.

    >>> phrases = Phrases()
    >>> [doc.metadata["bar"] for doc in phrases.invoke("push")]
    [57, 49]
    >>> phrases.invoke("push OR sparse")
    []
    """

    def _get_relevant_documents(self, query: str) -> list[Document]:
        if query not in BRIEFS:
            return []
        # Share completed rows. Each reader owns its document metadata.
        with _catalog_lock:
            ranked = _ranked_phrases(tuple(SOURCES.items()), tuple(BRIEFS))
        return [
            Document(
                page_content=f"Bar {bar}, {tags}, plucks {rhythm(bar).plucks}",
                metadata={"bar": bar},
            )
            for bar, tags in ranked[query]
        ]


class Reply(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    source_bar: Literal[49, 57, 65, 73, 89, 93]
    level_db: int = Field(ge=-6, le=0)
    attack_ms: int = Field(ge=0, le=40, multiple_of=2)


def validate(brief: str, matches: list[Document], proposal: Reply) -> dict:
    bar = proposal.source_bar
    if bar not in SOURCES or bar not in {doc.metadata["bar"] for doc in matches}:
        raise Refusal.SOURCE.error()
    slots = rhythm(bar).plucks
    if (
        brief not in BRIEFS
        or brief not in SOURCES[bar].split()
        or not {
            "sparse": 0 < len(slots) <= 2 and max(slots) < 6,
            "together": set(GUITAR).issubset(slots),
            "push": 5 in slots or 6 in slots,
        }[brief]
    ):
        raise Refusal.RHYTHM.error()
    return {
        "source": bar,
        "slots": slots,
        "attack": proposal.attack_ms,
        "level": proposal.level_db,
    }


async def _lane() -> Lane:
    try:
        return Lane(await asyncio.to_thread(configured))
    except (OSError, ValueError):
        raise Unavailable(Problem.IDENTITY) from None


async def aidentity() -> str:
    """Check the local model on the caller’s event loop."""
    lane = await _lane()
    return await lane.run(seconds=5)


def identity() -> str:
    return run_sync(aidentity)


def read_reply(result) -> Reply:
    """Keep the model's words private and give evaluators a reason they can count."""
    message = result.get("raw") if isinstance(result, Mapping) else None
    metadata = getattr(message, "response_metadata", None)
    if not isinstance(metadata, Mapping) or metadata.get("done_reason") != "stop":
        raise Refusal.INCOMPLETE.error()
    raw = read_object(getattr(message, "content", None), limit=1024)
    if type(raw.get("source_bar")) is not int:
        raise Refusal.BAR.error()
    try:
        return Reply.model_validate(raw)
    except ValidationError:
        raise Refusal.SOUND.error() from None


async def _choose(brief: str, docs: list[Document]) -> Reply:
    prompt = ChatPromptTemplate.from_messages(
        [
            (
                "system",
                (
                    "Arrange the glass plucks for a two-bar loop in 4/4. Slots are "
                    "zero-based eighths. Guitar stays on 0, 3, 6. Choose one listed source_bar. "
                    "Set level_db from -6 to 0 and attack_ms to an even number from 0 to 40."
                ),
            ),
            ("human", "{request}\nAvailable sources:\n{passages}"),
        ]
    )
    schema = Reply.model_json_schema()
    schema["properties"]["source_bar"]["enum"] = [doc.metadata["bar"] for doc in docs]
    lane = await _lane()

    async def generate(formatted):
        message = await lane.run(formatted, schema)
        return read_reply({"raw": message})

    return await (prompt | RunnableLambda(generate)).ainvoke(
        {
            "request": BRIEFS[brief],
            "passages": "\n".join(d.page_content for d in docs),
        }
    )


def _preview(brief, docs, pick, origin, started):
    answer = validate(brief, docs, pick)
    # A synchronous validator can finish after the loop's last cancellation point.
    if monotonic() - started >= REVIEW_SECONDS:
        raise TimeoutError("The review window ended.")
    return {**answer, "origin": origin}


async def asuggest(brief: str, local: bool) -> dict:
    """Await a proposal on the caller’s loop. Cancellation reaches the local client."""
    if not local:
        return await asyncio.to_thread(_example, brief)
    started = monotonic()
    async with asyncio.timeout(REVIEW_SECONDS):
        with tracing_context(enabled=False):
            docs = await Phrases().ainvoke(brief)
            if not docs:
                raise Refusal.SELECTION.error()
            pick = await _choose(brief, docs)
            return _preview(brief, docs, pick, "Local model", started)


def _example(brief: str) -> dict:
    started = monotonic()
    with tracing_context(enabled=False):
        docs = Phrases().invoke(brief)
    if not docs:
        raise Refusal.SELECTION.error()
    pick = Reply(source_bar=EXAMPLES[brief], level_db=-2, attack_ms=8)
    return _preview(brief, docs, pick, "Example", started)


def suggest(brief: str, local: bool) -> dict:
    """Use asuggest in a notebook. The recorded choice also works synchronously."""
    return run_sync(asuggest, brief, local) if local else _example(brief)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("brief", choices=BRIEFS)
    parser.add_argument("--local", action="store_true", help="ask the selected local model")
    args = parser.parse_args()
    name = "local" if args.local else "example"
    target = Path("rehearsals") / f"{name}-{args.brief}.html"
    started = monotonic()
    try:
        proposal = suggest(args.brief, args.local)
        elapsed = monotonic() - started
        content = window_seat(proposal=proposal)
        publish(target, content)
    except (ReplyError, Unavailable) as error:
        tag = f"{error.code}.{error.reason}" if error.reason else error.code
        parser.exit(1, f"[{tag}] {error} The original still plays.\n")
    except KeyboardInterrupt:
        parser.exit(
            130, "Request cancelled. Open the original Window Seat to keep playing.\n"
        )
    except (
        OSError,
        ValueError,
        KeyError,
        TypeError,
        sqlite3.Error,
        RuntimeError,
    ) as exc:
        if isinstance(exc, sqlite3.Error):
            action = "Use a Python build with SQLite FTS5."
        elif isinstance(exc, OSError) and not isinstance(exc, TimeoutError):
            action = "Check the rehearsal folder and available space."
        else:
            action = "Check the configured model or try the example."
        parser.exit(
            1,
            f"Preview unavailable ({type(exc).__name__}). {action} The original still plays.\n",
        )
    print(
        f"{proposal['origin']} · bar {proposal['source']} → bars 9–10 · "
        f"plucks {proposal['slots']} · {elapsed:.2f} s to proposal"
    )
    print(target.resolve().as_uri())


if __name__ == "__main__":
    main()
