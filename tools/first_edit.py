"""Build only the players used by the first-edit browser rehearsal."""

from pathlib import Path

from score import freeplay, patterns, rack, selector
from score.export import link_home, publish


def main():
    patterns.main()
    rack.main()
    selector.main()
    freeplay.publish_desk()
    path = Path("rehearsals/rack.html")
    publish(path.with_name("linked-rack.html"), link_home(path.read_bytes()))
    publish(
        path.with_name("local-room.html"), link_home(freeplay.desk(local=True), local=True)
    )


if __name__ == "__main__":
    main()
