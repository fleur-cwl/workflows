#!/usr/bin/env python3
"""Compare the results on the test data with what they should be.

Usage: test/compare.py RESULTS_DIR [-o REPORTS_DIR]

Runs adviso-compare (https://github.com/advISO-project/advISO_compare_tool) on
the tables in RESULTS_DIR:

  expected   against an earlier run of this workflow. Any difference is a
             failure, with exit status 1.
  published  against the finished genome, and the published sequence type,
             resistance genes and plasmid types. For information: the README
             explains the differences to expect.

Each leaves an HTML report. adviso-compare is used from the PATH if it is
there; otherwise uv (https://docs.astral.sh/uv/) downloads and runs it.
"""
import argparse
import json
import os
import shutil
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
WHEEL = ("https://github.com/advISO-project/advISO_compare_tool/releases/download/"
         "v1.0.0/adviso_compare-1.0.0-py3-none-any.whl"
         "#sha256=7864bd8866a7fe23f4549c4cb56115770f3969915775fac5d7e99c5fad2d8c2a")


def tool():
    if shutil.which("adviso-compare"):
        return ["adviso-compare"]
    if shutil.which("uvx"):
        return ["uvx", "--quiet", "--from", f"adviso-compare @ {WHEEL}", "adviso-compare"]
    sys.exit("This needs adviso-compare or uv on the PATH; see the README.")


def value(finding, side):
    v = (finding.get("values") or {}).get(side) or {}
    return (v.get("source") or {}).get("value", "?")


def compare(name, reference, results, table, reports):
    """Run one comparison; returns its number of findings."""
    query = os.path.join(results, table)
    if not os.path.exists(query):
        sys.exit(f"there is no {query}")
    out = os.path.join(reports, name)
    os.makedirs(out, exist_ok=True)
    before = set(os.listdir(out))
    p = subprocess.run(tool() + ["--reference", os.path.join(HERE, reference), "--query", query,
                                 "--configuration", os.path.join(HERE, f"compare-{name}.yaml"),
                                 "--output", out], capture_output=True, text=True)
    new = set(os.listdir(out)) - before
    if p.returncode not in (0, 1) or len(new) != 1:
        sys.exit(f"adviso-compare failed (exit status {p.returncode}):\n{p.stdout}{p.stderr}")
    report = os.path.join(out, new.pop())
    with open(os.path.join(report, "comparison-results.json")) as f:
        r = json.load(f)

    n = r["summary"]["records"]
    print(f"{name}: {n['matched']} of {n['reference']} rows found, "
          f"{n['extra']} unexpected, {r['summary']['values']['mismatched']} values differ")
    for f in r["findings"]:
        key = f["record_identity"]["canonical"] if f.get("record_identity") else []
        what = {"missing_record": "not found", "extra_record": "unexpected"}.get(f["code"])
        if f["code"] == "value_mismatch":
            what = f"{f['field']} {value(f, 'query')}, should be {value(f, 'reference')}"
        print("  " + " ".join(map(str, key)) + ": " + (what or f["message"]))
    print(f"  report: {os.path.join(report, 'comparison-report.html')}")
    return r["summary"]["findings"]["total"]


def main():
    p = argparse.ArgumentParser(description="Compare the results on the test data with what they should be.")
    p.add_argument("results", help="the workflow's --outdir")
    p.add_argument("-o", "--output", help="where to put the reports (default: RESULTS/comparison)")
    a = p.parse_args()
    reports = a.output or os.path.join(a.results, "comparison")
    failed = 0
    for table, file in [("types", "summary.tsv"), ("contigs", "contigs.tsv"), ("genes", "genes.tsv")]:
        compare(f"published-{table}", f"published-{table}.tsv", a.results, file, reports)
    for table in ["summary", "contigs", "genes"]:
        failed += compare(f"expected-{table}", f"expected-{table}.tsv", a.results, f"{table}.tsv", reports)
    print("FAILED: the results have changed" if failed else "PASSED: the results are as expected")
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
