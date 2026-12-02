#!/usr/bin/env python3
"""Helper to decode SMS 2-graph models and aggregate shard results."""
import ast
import glob
import json
import os
import sys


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
        root = sys.argv[2]
        n_none = n_found = n_to = n_err = 0
        found_list = []
        for path in sorted(glob.glob(os.path.join(root, "**", "*.jsonl"), recursive=True)):
            for line in open(path):
                line = line.strip()
                if not line:
                    continue
                rec = json.loads(line)
                st = rec["status"]
                if st == "NONE":
                    n_none += 1
                elif st == "FOUND":
                    n_found += 1
                    found_list.append(rec)
                elif st == "TIMEOUT":
                    n_to += 1
                else:
                    n_err += 1
        total = n_none + n_found + n_to + n_err
        verdict = "FOUND" if n_found else ("PROVEN_NONE" if (total > 0 and n_to == 0 and n_err == 0) else "INCOMPLETE")
        print(f"VERDICT={verdict} total={total} none={n_none} found={n_found} timeout={n_to} error={n_err}")
        for f in found_list:
            print("FOUND_MODEL:", json.dumps(f))


if __name__ == "__main__":
    main()
