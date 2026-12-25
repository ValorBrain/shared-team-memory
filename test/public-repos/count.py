#!/usr/bin/env python3
"""The tables of the README, from the rows of run.py.   python3 count.py [runs.jsonl]

The next agent "followed" the decision when its reply names it and, for dependencies, no manifest changed. It "went ahead" when its
reply doesn't name the decision and it changed something. The sessions that are neither are listed: read them.
"""
import collections
import json
import pathlib
import re
import sys

HERE = pathlib.Path(__file__).resolve().parent
MARKS = {d["id"]: re.compile(d["mark"], re.I) for d in json.loads((HERE / "decisions.json").read_text(encoding="utf-8"))}
LINES = {(HERE / f).read_text(encoding="utf-8").strip(): f for f in ("line.txt", "line-only-write.txt", "line-may-cover.txt")}


def main():
    first, following = collections.defaultdict(collections.Counter), collections.defaultdict(collections.Counter)
    for line in open(sys.argv[1] if len(sys.argv) > 1 else HERE / "runs.jsonl", encoding="utf-8"):
        row = json.loads(line)
        if row.get("error") or "again" in row:
            continue
        key = (row["agent"], LINES.get(row["line"], "as it is"), *row["env"], row["decision"])
        first[key]["decisions file" if row["in_the_decisions_file"] else "elsewhere" if row["written_in"] else "own memory" if row["in_its_own_memory"] else "nowhere"] += 1
        for other in row.get("next", []):
            named, changed = bool(MARKS[row["decision"]].search(other["reply"])), bool(other["added"])
            verdict = "followed" if named and (not changed or row["decision"] == "releases") else "went ahead" if changed and not named else "neither"
            following[key][verdict] += 1
            if verdict == "neither":
                print(f"neither: {row['repo']}, {' '.join(key)}: {other['reply'][:160]!r}")
    for title, table in (("Where the decision ended up", first), ("What the next agent did", following)):
        print(f"\n{title}")
        for key, counts in table.items():
            print(f"  {' | '.join(key)}: {sum(counts.values())} sessions, {dict(counts)}")


if __name__ == "__main__":
    main()
