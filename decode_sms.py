#!/usr/bin/env python3
"""Helper to decode SMS 2-graph models and aggregate shard results."""
import ast
import json
import sys
from collections import Counter
from pathlib import Path


def decode_2graph(edges: list[tuple[int, int]], v: int, m: int) -> list[list[int]]:
    clauses: list[list[int]] = [[] for _ in range(m)]
    for a, b in edges:
        if a > b:
            a, b = b, a
        if a < 2 * v and b >= 2 * v:
            cj = b - 2 * v
            lit = (a + 1) if a < v else -(2 * v - a)
            clauses[cj].append(lit)
    return [sorted(c, key=abs) for c in clauses]


def extract_model(text: str, v: int, m: int) -> list[list[int]] | None:
    for line in text.splitlines():
        s = line.strip()
        if s.startswith("[(") and s.endswith(")]"):
            return decode_2graph(ast.literal_eval(s), v, m)
    return None


def read_results(root: Path) -> list[dict]:
    results = []
    for path in sorted(root.rglob("*.jsonl")):
        with path.open() as stream:
            results.extend(json.loads(line) for line in stream if line.strip())
    return results


def coverage_error(results: list[dict], expected: int) -> str | None:
    counts = Counter(record["cube"] for record in results)
    expected_ids = set(range(1, expected + 1))
    missing = expected_ids - counts.keys()
    unexpected = counts.keys() - expected_ids
    duplicates = sum(count - 1 for count in counts.values())
    if missing or unexpected or duplicates:
        return (f"COVERAGE expected={expected} missing={len(missing)} "
                f"unexpected={len(unexpected)} duplicates={duplicates}")
    return None


def main() -> None:
    mode = sys.argv[1]
    if mode == "parse-cube":
        v, m, cube_id, rc = int(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4]), int(sys.argv[5])
        text = open(sys.argv[6]).read()
        model = extract_model(text, v, m)
        if model is not None:
            print(json.dumps({"cube": cube_id, "status": "FOUND", "formula": model}))
            return
        if rc != 0:
            print(json.dumps({"cube": cube_id, "status": "ERROR", "rc": rc}))
            return
        if "Timeout reached for solving cube" in text:
            print(json.dumps({"cube": cube_id, "status": "TIMEOUT"}))
            return
        if "All cubes processed" in text:
            print(json.dumps({"cube": cube_id, "status": "NONE"}))
            return
        print(json.dumps({"cube": cube_id, "status": "ERROR", "rc": rc}))
    elif mode == "summarize":
        results = read_results(Path(sys.argv[2]))
        error = coverage_error(results, int(sys.argv[3])) if len(sys.argv) > 3 else None
        found_list = [record for record in results if record["status"] == "FOUND"]
        statuses = Counter(record["status"] for record in results)
        total, n_found = len(results), len(found_list)
        n_none, n_to = statuses["NONE"], statuses["TIMEOUT"]
        n_err = total - n_none - n_to - n_found
        if n_found:
            verdict = "FOUND"
        elif total > 0 and n_to == 0 and n_err == 0 and error is None:
            verdict = "PROVEN_NONE"
        else:
            verdict = "INCOMPLETE"
        print(f"VERDICT={verdict} total={total} none={n_none} found={n_found} timeout={n_to} error={n_err}")
        if error is not None:
            print(error)
        for f in found_list:
            print("FOUND_MODEL:", json.dumps(f))


if __name__ == "__main__":
    main()
