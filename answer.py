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
import json
import os
import sqlite3
from contextlib import closing
from pathlib import Path
from time import monotonic
from typing import Literal

import httpx
from langchain_core.documents import Document
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.retrievers import BaseRetriever
from langchain_core.runnables import RunnableLambda
from langchain_ollama import ChatOllama
from langsmith import tracing_context
from ollama import RequestError, ResponseError
from pydantic import BaseModel, ConfigDict, Field

from score.arrangement import window_seat
from score.export import publish
from score.reference.duet import GUITAR
from score.window_seat import rhythm

SERVER = "http://127.0.0.1:11434"
MODEL = "qwen3:8b"
BRIEFS = {
    "sparse": "Leave room after the second pluck. Prefer the earlier offbeat.",
    "together": "Double all the guitar attacks. Favor the simplest answer.",
    "push": "Use the two-step rhythm with an extra pickup in the second half.",
}
# This allowlist is the entire readable corpus. All passages are in the original score.
SOURCES = {
    49: "push two-step displaced answer",
    57: "push two-step pickup",
    65: "together unison",
    73: "together extra pickups",
    89: "sparse early offbeat",
    93: "sparse single answer",
}
EXAMPLES = {"sparse": 89, "together": 65, "push": 57}


class Phrases(BaseRetriever):
    """Return approved bar references. Only a known topic can enter MATCH."""

    def _get_relevant_documents(self, query: str) -> list[Document]:
        if query not in BRIEFS:
            return []
        with closing(sqlite3.connect(":memory:")) as db:
            db.execute("CREATE VIRTUAL TABLE phrases USING fts5(tags)")
            db.executemany("INSERT INTO phrases(rowid,tags) VALUES (?,?)", SOURCES.items())
            rows = db.execute(
                "SELECT rowid, tags FROM phrases WHERE phrases MATCH ? "
                "ORDER BY bm25(phrases), rowid LIMIT 2",
                (query,),
            )
            return [
                Document(
                    page_content=f"Bar {bar}, {tags}, plucks {rhythm(bar).plucks}",
                    metadata={"bar": bar},
                )
                for bar, tags in rows
            ]


class Reply(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    source_bar: Literal[49, 57, 65, 73, 89, 93]
    level_db: int = Field(ge=-6, le=0)
    attack_ms: int = Field(ge=0, le=40, multiple_of=2)


def validate(brief: str, matches: list[Document], proposal: Reply) -> dict:
    bar = proposal.source_bar
    if bar not in SOURCES or bar not in {doc.metadata["bar"] for doc in matches}:
        raise ValueError("Choose a source in the current selection.")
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
        raise ValueError("The rhythm changed. Review the example before playing it.")
    return {
        "source": bar,
        "slots": slots,
        "attack": proposal.attack_ms,
        "level": proposal.level_db,
    }


def identity():
    # Resolve an installed local model before and after generation. Avoid proxy settings.
    payload = bytearray()
    with httpx.stream("GET", SERVER + "/api/tags", timeout=3, trust_env=False) as response:
        response.raise_for_status()
        for part in response.iter_bytes():
            if len(payload) + len(part) > 262144:
                raise ValueError("Check the local model catalog size.")
            payload.extend(part)
    for item in json.loads(payload)["models"]:
        if (
            item["name"] == MODEL
            and item.get("digest")
            and not item.get("remote_host")
            and not item.get("remote_model")
        ):
            return item["digest"]
    raise ValueError("Install the configured local model or use the example.")


def read_reply(result):
    message = result["raw"]
    text = message.content
    if (
        not isinstance(text, str)
        or len(text.encode()) > 1024
        or message.response_metadata.get("done_reason") != "stop"
    ):
        raise ValueError("Request a complete reply.")

    def unique(pairs):
        fields = dict(pairs)
        if len(fields) != len(pairs):
            raise ValueError("Choose one value for each parameter.")
        return fields

    raw = json.loads(text, object_pairs_hook=unique)
    if type(raw) is not dict or type(raw.get("source_bar")) is not int:
        raise ValueError("Use a whole bar number.")
    return Reply.model_validate(raw)


def suggest(brief, local):
    retriever = Phrases()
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
    started = monotonic()
    if local:
        if os.environ.get("OLLAMA_API_KEY"):
            raise ValueError("Use a local session with OLLAMA_API_KEY unset.")
        digest = identity()
        model = ChatOllama(
            model=MODEL,
            base_url=SERVER,
            temperature=0,
            reasoning=False,
            num_ctx=2048,
            num_predict=96,
            client_kwargs={"timeout": 30, "trust_env": False, "follow_redirects": False},
        ).with_structured_output(Reply, method="json_schema", include_raw=True)
        # Parsing helpers can recover incomplete JSON. Admit only the complete wire text.
        model = model | RunnableLambda(read_reply)
    else:
        model = RunnableLambda(
            lambda _: Reply(source_bar=EXAMPLES[brief], level_db=-2, attack_ms=8)
        )

    def arrange(docs):
        if not docs:
            raise ValueError("Choose an indexed arrangement.")
        pick = (prompt | model).invoke(
            {
                "request": BRIEFS[brief],
                "passages": "\n".join(d.page_content for d in docs),
            }
        )
        return validate(brief, docs, pick)

    with tracing_context(enabled=False):
        answer = (retriever | RunnableLambda(arrange)).invoke(brief)
    if local and identity() != digest:
        raise ValueError("The model changed. Run the request again.")
    if monotonic() - started > 45:
        raise TimeoutError("The review window ended.")
    return {**answer, "origin": "Local model" if local else "Example"}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("brief", choices=BRIEFS)
    parser.add_argument(
        "--local", action="store_true", help="ask the installed Ollama model"
    )
    args = parser.parse_args()
    name = "local" if args.local else "example"
    target = Path("rehearsals") / f"{name}-{args.brief}.html"
    started = monotonic()
    try:
        proposal = suggest(args.brief, args.local)
        elapsed = monotonic() - started
        content = window_seat(proposal=proposal)
        publish(target, content)
    except KeyboardInterrupt:
        parser.exit(
            130, "Request cancelled. Open the original Window Seat to keep playing.\n"
        )
    except (
        OSError,
        ValueError,
        KeyError,
        TypeError,
        httpx.HTTPError,
        RequestError,
        ResponseError,
        sqlite3.Error,
        RuntimeError,
    ) as exc:
        # The provider may put prompt text or response content in an error message.
        if args.local and os.environ.get("OLLAMA_API_KEY"):
            action = "Use a local session with OLLAMA_API_KEY unset."
        elif isinstance(exc, (ConnectionError, httpx.HTTPError, RequestError, ResponseError)):
            action = "Check the local Ollama service or run the example."
        elif isinstance(exc, sqlite3.Error):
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
