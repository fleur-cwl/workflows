#!/usr/bin/env python3
"""Compare the evidence so far with the known answers, and write a report.

Usage: report.py [EVIDENCE.db] [-o REPORT.html] [--version HASH]

EVIDENCE.db is what `fleur export` made (default: evidence.db). Everything is
worked out from it again each time, by these rules:

- Only runs of one version of the workflow count together: the latest one's, or
  that of --version. The version is Fleur's hash of the workflow's files, and
  the resistance database.
- The first result of an isolate counts. Later ones don't replace it, but are
  reported if they differ.
- Isolates that the workflow itself failed for their quality aren't right or wrong.
  They are listed, and left out of the measures.
- An isolate is right or wrong as a whole, for each measure in plan.json. The
  intervals are exact (Clopper-Pearson) ones over isolates.
- Names of genes match if one is a broader name for the other, or if they are
  alleles of the same gene (see answers/gene-names.tsv).
- These count neither as missed nor as unexpected: genes that are incomplete in
  the finished genome (under 80% of it, or interrupted), and those outside NCBI's
  core set of resistance genes, such as the blaEC that every E. coli has.
- The goals are judged once, when the planned isolates are all there.
"""
import argparse
import collections
import csv
import html
import json
import os
import sqlite3
import sys

HERE = os.path.dirname(os.path.abspath(__file__))


def read_tsv(*path):
    with open(os.path.join(HERE, *path), newline="") as f:
        return list(csv.DictReader(f, delimiter="\t"))


# --- Statistics

def binomial_tail(k, n, p):
    """P(at least k of n)"""
    term, total = (1 - p) ** n, 0.0
    if p >= 1:
        return 1.0
    for i in range(n + 1):
        if i >= k:
            total += term
        term *= (n - i) / (i + 1) * p / (1 - p)
    return min(total, 1.0)


def interval(k, n, confidence):
    """The exact (Clopper-Pearson) interval of a proportion."""
    def solve(k, target):
        low, high = 0.0, 1.0
        for _ in range(60):
            mid = (low + high) / 2
            low, high = (mid, high) if binomial_tail(k, n, mid) < target else (low, mid)
        return low
    tail = (1 - confidence) / 2
    return (solve(k, tail) if k else 0.0, solve(k + 1, 1 - tail) if k < n else 1.0)


# --- Names of genes

class Names:
    def __init__(self, rows):
        self.nodes = {r["name"]: r for r in rows}

    def broader(self, name):
        """The name and all broader ones."""
        names = [name]
        while name in self.nodes:
            name = self.nodes[name]["broader"]
            names.append(name)
        return names

    def gene(self, name):
        """The gene that an allele is one of: blaSHV for blaSHV-11."""
        while name in self.nodes and self.nodes[name]["allele"] == "1" and self.nodes[name]["broader"] in self.nodes:
            name = self.nodes[name]["broader"]
        symbol = self.nodes[name]["symbol"] if name in self.nodes else name
        # blaOXA is the symbol of unrelated groups, such as those of OXA-1 and OXA-48
        return name if symbol == "blaOXA" else symbol

    def same(self, a, b):
        return a in self.broader(b) or b in self.broader(a) or self.gene(a) == self.gene(b)


# --- The evidence

def load_evidence(path, version):
    if not os.path.exists(path):
        sys.exit(f"There is no {path}. Make it with `fleur export --db {path}`.")
    db = sqlite3.connect(path)
    db.row_factory = sqlite3.Row
    runs = []
    for r in db.execute("SELECT * FROM run WHERE document LIKE '%/bacterial-typing.cwl' ORDER BY started_at"):
        inputs = json.loads(r["inputs"] or "{}")
        database = inputs.get("resistance_database") or "ncbi"
        runs.append({**dict(r), "database": database, "version": f"{r['workflow_hash']} {database}",
                     "samples": [s["id"] for s in inputs.get("samples") or []]})
    if not runs:
        sys.exit(f"{path} has no runs of bacterial-typing.cwl.")
    if version:
        chosen = {r["version"] for r in runs if (r["workflow_hash"] or "").startswith(version)}
        if len(chosen) != 1:
            sys.exit(f"{len(chosen)} versions match {version}.")
        chosen = chosen.pop()
    else:
        chosen = runs[-1]["version"]
    others = len({r["version"] for r in runs} - {chosen})
    runs = [r for r in runs if r["version"] == chosen]

    results = collections.defaultdict(list)  # sample: its results, first to last
    if db.execute("SELECT 1 FROM result_table WHERE name = 'isolate'").fetchone():
        for r in runs:
            genes = collections.defaultdict(set)
            for g in db.execute("SELECT sample, name FROM gene WHERE kind = 'resistance gene' AND run_id = ?",
                                [r["run_id"]]):
                genes[g["sample"]].add(g["name"])
            for i in db.execute("SELECT * FROM isolate WHERE run_id = ?", [r["run_id"]]):
                i = {"qc": None, "qc_notes": None, **dict(i)}  # not in results of earlier versions
                results[i["sample"]].append({"run": r, "type": i["sequence_type"] or "-", "genes": genes[i["sample"]],
                                             "genome_fraction": i["genome_fraction"], "contigs": i["contigs"],
                                             "qc": i["qc"], "qc_notes": i["qc_notes"]})
    return runs, others, results


def judge(isolate, result, answer_type, answer_genes, names):
    """Compare one isolate's result with its known answers."""
    whole, either = {}, []
    for g in answer_genes:
        if (g["scope"] != "core" or float(g["coverage"]) < 80
                or g["method"].startswith(("PARTIAL", "INTERNAL_STOP"))):
            either.append(g["node"])
        else:
            whole.setdefault(names.gene(g["node"]), []).append(g["node"])
    found = result["genes"]
    missed = [gene for gene, nodes in whole.items() if not any(names.same(n, f) for n in nodes for f in found)]
    known = [n for nodes in whole.values() for n in nodes] + either
    extra = [f for f in found if not any(names.same(n, f) for n in known)]
    return {**isolate, **result, "answer_type": answer_type, "known_genes": sorted(whole),
            "missed_genes": sorted(missed), "extra_genes": sorted(extra),
            "type_right": result["type"] == answer_type,
            "right": {"type": result["type"] == answer_type, "missed": not missed, "extra": not extra}}


def analyse(plan, runs, results):
    isolates = {i["id"]: i for i in read_tsv("isolates.tsv")}
    types = {t["sample"]: t["sequence_type"] for t in read_tsv("answers", "types.tsv")}
    answers = collections.defaultdict(list)
    for g in read_tsv("answers", "genes.tsv"):
        answers[g["sample"]].append(g)
    names = Names(read_tsv("answers", "gene-names.tsv"))

    judged = [judge(isolates[s], r[0], types[s], answers[s], names) for s, r in results.items() if s in isolates]
    judged.sort(key=lambda j: j["run"]["started_at"])
    failed = [j for j in judged if j["qc"] == "fail"]
    judged = [j for j in judged if j["qc"] != "fail"]
    points, n = [], 0
    for run in runs:
        new = [j for j in judged if j["run"]["run_id"] == run["run_id"]]
        if new:
            n += len(new)
            row = {"run": run, "n": n, "tried": n + sum(j["run"]["started_at"] <= run["started_at"] for j in failed)}
            for m in plan["measures"]:
                k = sum(j["right"][m["id"]] for j in judged[:n])
                row[m["id"]] = (k, *interval(k, n, plan["confidence"]))
            points.append(row)

    genes = collections.defaultdict(lambda: {"present": 0, "missed": [], "extra": []})
    for j in judged:
        for g in j["known_genes"]:
            genes[g]["present"] += 1
        for g in j["missed_genes"]:
            genes[g]["missed"].append(j["id"])
        for g in j["extra_genes"]:
            genes[names.gene(g)]["extra"].append(j["id"])
    return {
        "judged": judged, "failed": failed, "points": points, "genes": genes,
        "changed": sorted(s for s, r in results.items() if s in isolates
                          and any((x["type"], x["genes"]) != (r[0]["type"], r[0]["genes"]) for x in r[1:])),
        "repeated": sum(len(r) > 1 for s, r in results.items() if s in isolates),
        "no_result": sorted({s for r in runs for s in r["samples"] if s in isolates} - set(results)),
        "unplanned": sorted(set(results) - set(isolates)),
    }


def verdict(plan, measure, point):
    if point["tried"] < plan["planned_isolates"]:
        return "early", f"Not judged yet: {point['tried']} of {plan['planned_isolates']} isolates"
    return ("met", "Goal met") if point[measure["id"]][1] >= measure["goal"] else ("not-met", "Goal not met")


# --- The report

def pct(x):
    return f"{100 * x:.0f}%"


def chart(plan, m, points):
    """How the share of isolates that are right, and its interval, developed."""
    w, h, left, right, top, bottom = 340, 230, 40, 14, 14, 36
    x = lambda n: left + (w - left - right) * n / plan["planned_isolates"]
    y = lambda p: top + (h - top - bottom) * (1 - p)
    out = [f'<svg viewBox="0 0 {w} {h}" role="img" aria-label="{html.escape(m["title"])}, by number of isolates. '
           'The values are in the table below.">']
    for p in (0, .25, .5, .75, 1):
        out.append(f'<path class="{"axis" if p == 0 else "grid"}" d="M{left} {y(p):.1f}H{w - right}"/>'
                   f'<text class="tick" x="{left - 6}" y="{y(p) + 4:.1f}" text-anchor="end">{pct(p)}</text>')
    for q in points:
        out.append(f'<text class="tick" x="{x(q["n"]):.1f}" y="{h - bottom + 16}" text-anchor="middle">{q["n"]}</text>')
    out.append(f'<text class="tick" x="{(left + w - right) / 2}" y="{h - 4}" text-anchor="middle">isolates</text>')
    out.append(f'<path class="goal" d="M{left} {y(m["goal"]):.1f}H{w - right}"/>'
               f'<text class="tick" x="{left + 4}" y="{y(m["goal"]) + 14:.1f}">goal {pct(m["goal"])}</text>')
    xs = [(x(q["n"]), *[y(v) for v in (q[m["id"]][0] / q["n"], *q[m["id"]][1:])]) for q in points]
    if len(xs) > 1:
        out.append('<path class="band" d="M' + "L".join(f"{a:.1f} {hi:.1f}" for a, _, _, hi in xs)
                   + "L" + "L".join(f"{a:.1f} {lo:.1f}" for a, _, lo, _ in reversed(xs)) + 'Z"/>')
        out.append('<path class="line" d="M' + "L".join(f"{a:.1f} {p:.1f}" for a, p, _, _ in xs) + '"/>')
    for (a, p, lo, hi), q in zip(xs, points):
        k, low, high = q[m["id"]]
        out.append(f'<path class="whisker" d="M{a:.1f} {hi:.1f}V{lo:.1f}"/><circle class="dot" cx="{a:.1f}" cy="{p:.1f}" r="5"/>'
                   f'<rect class="hit" tabindex="0" x="{a - 14:.1f}" y="{top}" width="28" height="{h - top - bottom}" '
                   f'data-value="{k} of {q["n"]} ({pct(k / q["n"])})" '
                   f'data-label="95% interval: {pct(low)} to {pct(high)}. Goal: {pct(m["goal"])}"/>')
    return "".join(out) + "</svg>"


def table(header, rows, numbers=()):
    cell = lambda tag, i, v: f'<{tag}{" class=num" if i in numbers else ""}>{v}</{tag}>'
    line = lambda tag, r: "<tr>" + "".join(cell(tag, i, v) for i, v in enumerate(r)) + "</tr>"
    return ('<div class="scroll"><table><thead>' + line("th", header) + "</thead><tbody>"
            + "".join(line("td", r) for r in rows) + "</tbody></table></div>")


def write_report(path, plan, runs, others, a):
    e = html.escape
    last, measures, judged = a["points"][-1], plan["measures"], a["judged"]
    icon = {"met": "✓", "not-met": "✕", "early": "…"}
    cards = []
    for m in measures:
        k, low, high = last[m["id"]]
        state, words = verdict(plan, m, last)
        cards.append(f'<section class="card"><h3>{e(m["title"])}</h3><p class="big">{k} of {last["n"]}</p>'
                     f'<p class="sub">95% interval: {pct(low)} to {pct(high)}</p>'
                     f'<p class="state {state}"><span aria-hidden="true">{icon[state]}</span> {words}</p>'
                     f'{chart(plan, m, a["points"])}</section>')

    progress = table(["Run", "Started (UTC)", "Isolates"] + [e(m["title"]) for m in measures],
                     [[e(q["run"]["name"]), q["run"]["started_at"][:16].replace("T", " "), q["n"]]
                      + [f'{q[m["id"]][0]} ({pct(q[m["id"]][1])} to {pct(q[m["id"]][2])})' for m in measures]
                      for q in a["points"]], {2, 3, 4, 5})

    species = collections.defaultdict(list)
    for j in judged:
        species[j["species"]].append(j)
    by_species = table(["Species", "Isolates", "Sequence types"] + [e(m["title"]) for m in measures],
                       [[f"<i>{e(s)}</i>", len(js), len({j["answer_type"] for j in js} - {"-"})]
                        + [sum(j["right"][m["id"]] for j in js) for m in measures]
                        for s, js in sorted(species.items())], {1, 2, 3, 4, 5})

    wrong = [j for j in judged if not all(j["right"].values())]
    differences = table(
        ["Isolate", "Species", "Sequence type", "Missed", "Unexpected", "Genome covered"],
        [[e(j["id"]), f"<i>{e(j['species'])}</i>",
          e(j["type"]) if j["type_right"] else f"{e(j['type'])}, should be {e(j['answer_type'])}",
          e(", ".join(j["missed_genes"])) or "–", e(", ".join(j["extra_genes"])) or "–",
          "–" if j["genome_fraction"] is None else f"{j['genome_fraction']:.1f}%"] for j in wrong], {5}) \
        if wrong else "<p>None.</p>"

    present = sum(g["present"] for g in a["genes"].values())
    missed = sum(len(g["missed"]) for g in a["genes"].values())
    extra = sum(len(g["extra"]) for g in a["genes"].values())
    gene_rows = sorted(a["genes"].items(), key=lambda g: (-len(g[1]["missed"]) - len(g[1]["extra"]), -g[1]["present"], g[0]))
    by_gene = table(["Gene", "Isolates with it", "Found", "Missed", "Unexpected"],
                    [[e(n), g["present"], g["present"] - len(g["missed"]), len(g["missed"]) or "–", len(g["extra"]) or "–"]
                     for n, g in gene_rows], {1, 2, 3, 4})

    run = runs[-1]
    notes = []
    if a["failed"]:
        notes.append("<strong>Not assessed, as the workflow failed their quality:</strong> "
                     + e("; ".join(f"{j['id']} ({j['qc_notes']})" for j in a["failed"])) + ".")
    if a["no_result"]:
        notes.append(f"<strong>No result yet for isolates that were tried:</strong> {e(', '.join(a['no_result']))}. "
                     "They aren't counted, so the numbers may look better than they are.")
    if a["changed"]:
        notes.append(f"<strong>Different results when run again:</strong> {e(', '.join(a['changed']))}. "
                     "The first result counts.")
    elif a["repeated"]:
        notes.append(f"{a['repeated']} isolates were run again, with the same results.")
    if others:
        notes.append(f"The evidence also has runs of {others} other version{'s' if others > 1 else ''} of the workflow. They aren't counted.")
    if a["unplanned"]:
        notes.append(f"Not counted, as they aren't in the plan: {e(', '.join(a['unplanned']))}.")
    if any(r["workflow_modified"] for r in runs):
        notes.append("Some runs used workflow files that weren't committed to git.")
    facts = [("Workflow", f"commit {e((run['workflow_commit'] or 'unknown')[:10])}, files {e((run['workflow_hash'] or 'unknown')[:10])}"),
             ("Resistance database", e(run["database"])),
             ("Run with", "Fleur " + e(", ".join(sorted({r["fleur_version"] or "unknown" for r in runs}))))]

    with open(os.path.join(HERE, "report.html")) as f:
        page = f.read()
    for key, value in {
        "CARDS": "".join(cards), "PROGRESS": progress, "SPECIES": by_species, "DIFFERENCES": differences,
        "GENES": by_gene, "NOTES": "".join(f"<p class=note>{n}</p>" for n in notes),
        "FACTS": "".join(f"<div><dt>{k}</dt><dd>{v}</dd></div>" for k, v in facts),
        "GENE_TOTALS": f"Of {present} genes in the finished genomes, {present - missed} were found and {missed} missed; "
                       f"{extra} more were unexpected.",
        "GOAL": e("; ".join(f"{m['title'].lower()}, {pct(m['goal'])}" for m in measures)),
        "PLANNED": str(plan["planned_isolates"]),
    }.items():
        page = page.replace("{{" + key + "}}", value)
    with open(path, "w") as f:
        f.write(page)


def main():
    p = argparse.ArgumentParser(description="Compare the evidence so far with the known answers.")
    p.add_argument("evidence", nargs="?", default="evidence.db")
    p.add_argument("-o", "--output", default="validation-report.html")
    p.add_argument("--version", help="the start of a workflow's hash (default: the latest run's)")
    args = p.parse_args()
    with open(os.path.join(HERE, "plan.json")) as f:
        plan = json.load(f)
    runs, others, results = load_evidence(args.evidence, args.version)
    a = analyse(plan, runs, results)
    if not a["points"]:
        sys.exit("There are no results of the planned isolates yet.")
    last = a["points"][-1]
    print(f"{last['tried']} of {plan['planned_isolates']} isolates, {len(a['failed'])} of them not assessed, {len(a['points'])} run{'s' if len(a['points']) > 1 else ''}")
    for m in plan["measures"]:
        k, low, high = last[m["id"]]
        print(f"  {m['title']}: {k} of {last['n']} ({pct(low)} to {pct(high)}). {verdict(plan, m, last)[1]}")
    for j in a["judged"]:
        wrong = [] if j["type_right"] else [f"sequence type {j['type']}, should be {j['answer_type']}"]
        wrong += [f"{what} {', '.join(j[key])}" for what, key in
                  [("missed", "missed_genes"), ("unexpected", "extra_genes")] if j[key]]
        if wrong:
            print(f"  {j['id']}: {'; '.join(wrong)}")
    for j in a["failed"]:
        print(f"  {j['id']}: not assessed. {j['qc_notes']}")
    if a["no_result"]:
        print(f"  No result yet: {', '.join(a['no_result'])}")
    if a["changed"]:
        print(f"  Different when run again: {', '.join(a['changed'])}")
    write_report(args.output, plan, runs, others, a)
    print(f"Report: {args.output}")


if __name__ == "__main__":
    main()
