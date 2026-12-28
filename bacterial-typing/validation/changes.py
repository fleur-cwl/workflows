#!/usr/bin/env python3
"""What a change of the workflow did: compare two versions on the same isolates.

Usage: changes.py EVIDENCE.db OLD NEW     (the starts of the workflows' hashes)

Lists every isolate of which the answers differ from the known ones in only one
of the versions, or differ in another way.
"""
import collections
import json
import os
import sys

sys.dont_write_bytecode = True
import report


def state(j):
    """What is wrong with an isolate's answers, or that it wasn't assessed."""
    if j["qc"] == "fail":
        return "not assessed"
    wrong = [] if j["type_right"] else [f"type {j['type']}"]
    wrong += [f"{what} {', '.join(j[key])}" for what, key in
              [("missed", "missed_genes"), ("unexpected", "extra_genes")] if j[key]]
    return "; ".join(wrong) or "right"


def main():
    if len(sys.argv) != 4:
        sys.exit(__doc__)
    with open(os.path.join(report.HERE, "plan.json")) as f:
        plan = json.load(f)
    versions = []
    for version in sys.argv[2:]:
        runs, _, results = report.load_evidence(sys.argv[1], version)
        a = report.analyse(plan, runs, results)
        versions.append({j["id"]: state(j) for j in a["judged"] + a["failed"]})
    old, new = versions
    both = [i for i in old if i in new]
    print(f"{len(both)} isolates in both versions")
    for name, v in (("old", old), ("new", new)):
        n = collections.Counter(v[i] if v[i] in ("right", "not assessed") else "with differences" for i in both)
        print(f"  {name}: {n['right']} right, {n['with differences']} with differences, {n['not assessed']} not assessed")
    for i in both:
        if old[i] != new[i]:
            print(f"  {i}: {old[i]}\n      now: {new[i]}")


if __name__ == "__main__":
    main()
