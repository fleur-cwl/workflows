#!/usr/bin/env python3
"""How much sequencing does the workflow need? Runs good isolates cut to lower depths.

Usage: depth/run.py EVIDENCE.db [Fleur's options, such as --container-engine apptainer]

- The isolates: of each species, the two with the most resistance genes, of those
  that the workflow got wholly right in EVIDENCE.db and that keep at least 25x
  after trimming.
- The depths are of the raw reads, always the start of the same files. 30x is what
  EVIDENCE.db has.
- As it is, the workflow lets shovill guess the size of the genome, and drop reads
  if there seem to be too many. Isolates where it dropped some are run again with
  the right size, in a copy of the workflow that passes it on ("size given").
- To save space, one depth is run at a time, and its reads and intermediate files
  are deleted once its results are in depth/depth.db and depth/reads.tsv.
"""
import csv
import gzip
import importlib.util
import json
import os
import re
import shutil
import sqlite3
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
TOP = os.path.dirname(HERE)
WORKFLOW = os.path.dirname(TOP)
TEMP = os.path.join(TOP, "data", "depth")
DEPTHS = [5, 8, 10, 15, 20, 25]
READS = ["sample", "isolate", "raw_depth", "size_given", "trimmed_depth", "reads_kept", "shovill_size", "shovill_kept"]

spec = importlib.util.spec_from_file_location("report", os.path.join(TOP, "report.py"))
report = importlib.util.module_from_spec(spec)
sys.dont_write_bytecode = True
spec.loader.exec_module(report)


def genome_length(isolate):
    with gzip.open(os.path.join(TOP, "data", "genomes", f"{isolate}.fasta.gz"), "rt") as f:
        return sum(len(line.strip()) for line in f if line[0] != ">")


def log_of(db, run, step, sample):
    d = db.execute("SELECT workdir FROM task WHERE run_id = ? AND step LIKE ? AND tag = ? ORDER BY task_no DESC",
                   [run, f"%{step}", sample]).fetchone()[0]
    return "".join(open(os.path.join(d, n)).read() for n in (".command.err", ".command.out")
                   if os.path.exists(os.path.join(d, n)))


def read_numbers(db, run, sample, isolate, raw_depth, size_given):
    """What trimming and shovill did to the reads, from their logs."""
    trim, assemble = log_of(db, run, "trim", sample), log_of(db, run, "assemble", sample)
    bases = [int(b) for b in re.findall(r"total bases: (\d+)", trim)]   # R1, R2 before; R1, R2 after
    reads = [int(r) for r in re.findall(r"total reads: (\d+)", trim)]
    kept = re.search(r"Subsampling reads by factor ([\d.]+)", assemble)
    return [sample, isolate, raw_depth, size_given, round(sum(bases[2:]) / genome_length(isolate), 1),
            round(sum(reads[2:]) / sum(reads[:2]), 3), re.search(r"Using genome size (\d+)", assemble).group(1),
            kept.group(1) if kept else 1]


def judged(evidence):
    with open(os.path.join(TOP, "plan.json")) as f:
        plan = json.load(f)
    runs, _, results = report.load_evidence(evidence, None)
    return report.analyse(plan, runs, results)["judged"]


def append(rows, new=False):
    with open(os.path.join(HERE, "reads.tsv"), "w" if new else "a", newline="") as f:
        csv.writer(f, delimiter="\t", lineterminator="\n").writerows(rows)


def run(workflow, rows, options, size_given, raw_depth):
    """Run samples [name, isolate, scheme, size], save the results, return the reads' numbers.

    Each has a run of its own: when an assembly fails, so does the whole run."""
    work, evidence = os.path.join(TEMP, "work"), os.path.join(HERE, "depth.db")

    def run_one(row):
        name, isolate, scheme, size = row
        sheet = os.path.join(TEMP, f"{name}.csv")
        with open(sheet, "w") as f:
            f.write("id,r1,r2,reference,mlst_scheme" + (",genome_size\n" if size_given else "\n"))
            f.write(f"{name},{isolate}_R1.fastq.gz,{isolate}_R2.fastq.gz,../genomes/{isolate}.fasta.gz,{scheme}"
                    + (f",{size}\n" if size_given else "\n"))
        p = subprocess.run(["fleur", "run", "-q", "-w", work, "--outdir", os.path.join(TEMP, "results", name),
                            *options, workflow, "--samples", sheet], capture_output=True, text=True)
        if p.returncode:
            print(f"  {name} failed: {p.stderr.strip().splitlines()[-1].strip()}", flush=True)

    with ThreadPoolExecutor(3) as pool:
        list(pool.map(run_one, rows))
    p = subprocess.run(["fleur", "export", "-w", work, "--all", "--db", evidence,
                        "--tables", os.path.join(WORKFLOW, "bacterial-typing.export.yml")], capture_output=True, text=True)
    db = sqlite3.connect(evidence)
    numbers = []
    for name, isolate, _, _ in rows:
        found = db.execute("SELECT DISTINCT r.run_id, r.status FROM run r JOIN task t USING (run_id) WHERE t.tag = ?", [name]).fetchone()
        if not found or (found[1] == "succeeded"
                         and not db.execute("SELECT 1 FROM isolate WHERE sample = ?", [name]).fetchone()):
            sys.exit(f"The results of {name} weren't exported:\n{p.stderr}")
        numbers.append(read_numbers(db, found[0], name, isolate, raw_depth, size_given))
    db.close()
    append(numbers)
    shutil.rmtree(work)
    shutil.rmtree(os.path.join(TEMP, "results"))
    return numbers


def with_size():
    """A copy of the workflow in which a sample can have a genome_size."""
    copy = os.path.join(TEMP, "workflow")
    shutil.rmtree(copy, ignore_errors=True)
    os.makedirs(copy)
    shutil.copytree(os.path.join(WORKFLOW, "tools"), os.path.join(copy, "tools"))
    for name, changes in {
        "bacterial-typing.cwl": [("          mlst_scheme: {type: string?,", "          genome_size: string?\n          mlst_scheme: {type: string?,")],
        "isolate.cwl": [("        mlst_scheme: string?", "        genome_size: string?\n        mlst_scheme: string?"),
                        ("      r2: trim/out_fastq2\n", "      r2: trim/out_fastq2\n      genome_size: {source: sample, valueFrom: $(self.genome_size)}\n")],
    }.items():
        with open(os.path.join(WORKFLOW, name)) as f:
            text = f.read()
        for old, new in changes:
            assert text.count(old) == 1, f"{name} has changed: {old}"
            text = text.replace(old, new)
        with open(os.path.join(copy, name), "w") as f:
            f.write(text)
    return os.path.join(copy, "bacterial-typing.cwl")


def main():
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    evidence, options = sys.argv[1], sys.argv[2:]
    os.makedirs(TEMP, exist_ok=True)
    done = judged(evidence)
    if os.path.exists(os.path.join(HERE, "reads.tsv")):  # those runs may have been cleaned since
        numbers = [list(r.values()) for r in report.read_tsv("depth", "reads.tsv") if r["raw_depth"] == "30"]
    else:
        db = sqlite3.connect(evidence)
        numbers = [read_numbers(db, j["run"]["run_id"], j["id"], j["id"], 30, 0) for j in done]
        db.close()
    append([READS] + numbers, new=True)

    trimmed = {n[0]: float(n[4]) for n in numbers}
    good = [j for j in done if all(j["right"].values()) and trimmed[j["id"]] >= 25]
    good.sort(key=lambda j: (j["species"], -len(j["known_genes"]), j["id"]))
    chosen = [j for i, j in enumerate(good) if [g["species"] for g in good[:i]].count(j["species"]) < 2]
    print("Isolates:", ", ".join(f"{j['id']} ({len(j['known_genes'])} genes)" for j in chosen), flush=True)

    sized = with_size()
    for depth in DEPTHS:
        for j in chosen:
            pairs = int(j["pairs"]) * depth // 30
            for r in ("R1", "R2"):
                with gzip.open(os.path.join(TOP, "data", "reads", f"{j['id']}_{r}.fastq.gz")) as src, \
                        gzip.open(os.path.join(TEMP, f"{j['id']}_{r}.fastq.gz"), "wb", 1) as dst:
                    for _ in range(4 * pairs):
                        dst.write(src.readline())
        rows = [[f"{j['id']}_{depth}x", j["id"], j["mlst_scheme"], genome_length(j["id"])] for j in chosen]
        numbers = run(os.path.join(WORKFLOW, "bacterial-typing.cwl"), rows, options, 0, depth)
        dropped = {n[1] for n in numbers if float(n[7]) < 1}
        again = [[f"{r[0]}_sized", *r[1:]] for r in rows if r[1] in dropped]
        if again:
            run(sized, again, options, 1, depth)
        print(f"{depth}x done; {len(again)} run again with the size given", flush=True)
    shutil.rmtree(TEMP)


if __name__ == "__main__":
    main()
