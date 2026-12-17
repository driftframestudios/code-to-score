"""Build only the players used by the first-edit browser rehearsal."""

from pathlib import Path

from score import freeplay, home, patterns, rack, selector
from score.export import link_home, page, publish


def main():
    patterns.main()
    rack.main()
    selector.main()
    path = Path("rehearsals/rack.html")
    banks = freeplay.publish_banks(path.parent)
    publish(path.with_name("freeplay.html"), link_home(freeplay.desk(banks)))
    publish(path.with_name("linked-rack.html"), link_home(path.read_bytes()))
    publish(
        path.with_name("first-home.html"),
        link_home(page("home", home.comparisons())),
    )
    enabled = freeplay.desk(banks, local=True)
    publish(path.with_name("local-room.html"), link_home(enabled, local=True))
    publish(path.with_name("hosted-room.html"), link_home(enabled, hosted=True))


if __name__ == "__main__":
    main()
