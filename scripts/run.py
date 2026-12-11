"""Run this repository's analyzer on one UTF-8 JSON file."""
import argparse
import json
from pathlib import Path
import sys

from engine import analyze

MAX_BYTES = 4 * 1024 * 1024


def unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("duplicate JSON property")
        result[key] = value
    return result


def reject_constant(_):
    raise ValueError("non-standard JSON number")


def main():
    parser = argparse.ArgumentParser(description=analyze.__doc__)
    parser.add_argument("input", type=Path, help="UTF-8 JSON file, at most 4 MiB")
    args = parser.parse_args()
    try:
        if not args.input.is_file():
            raise ValueError("expected a regular input file")
        with args.input.open("rb") as source:
            raw = source.read(MAX_BYTES + 1)
        if len(raw) > MAX_BYTES:
            raise ValueError("input exceeds 4 MiB")
        data = json.loads(raw.decode("utf-8-sig"), object_pairs_hook=unique_object,
                          parse_constant=reject_constant)
        report = analyze(data)
    except (OSError, ValueError, RecursionError) as error:
        print(json.dumps({"error": str(error)}, ensure_ascii=True), file=sys.stderr)
        return 2
    print(json.dumps(report, ensure_ascii=True, sort_keys=True, separators=(",", ":")))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
