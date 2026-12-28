#!/usr/bin/env python3
"""Choose the isolates: isolates.tsv, to develop with, and held-out.tsv, to leave
alone until the workflow is finished. It was run once: run again, it may choose
others, as FDA-ARGOS grows.

From FDA-ARGOS (PRJNA231221): for each species, the isolates that have a complete
genome in RefSeq and paired Illumina reads for 30x coverage of it, in the order
of the SHA-256 of their BioSample accessions. That order has nothing to do with
what the isolates are like, and nobody chose it. The first of each species are to
develop with, in batches that have two of each, and the next are held out.
"""
import csv
import hashlib
import io
import json
import os
import urllib.request

PROJECT = "PRJNA231221"
SPECIES = {"Escherichia coli": "ecoli_achtman_4", "Klebsiella pneumoniae": "klebsiella",
           "Staphylococcus aureus": "saureus"}
BATCHES, PER_BATCH, HELD_OUT, COVERAGE = 4, 2, 8, 30


def get(url):
    with urllib.request.urlopen(url, timeout=120) as r:
        return r.read().decode()


def reads():
    """{BioSample: its Illumina runs}"""
    fields = "run_accession,sample_accession,instrument_platform,library_layout,library_strategy,read_count,base_count,fastq_ftp"
    text = get("https://www.ebi.ac.uk/ena/portal/api/filereport?result=read_run&format=tsv&limit=0"
               f"&accession={PROJECT}&fields={fields}")
    found = {}
    for r in csv.DictReader(io.StringIO(text), delimiter="\t"):
        files = [f for f in r["fastq_ftp"].split(";") if f.endswith(("_1.fastq.gz", "_2.fastq.gz"))]
        if (r["instrument_platform"], r["library_layout"], r["library_strategy"]) == ("ILLUMINA", "PAIRED", "WGS") \
                and len(files) == 2:
            found.setdefault(r["sample_accession"], []).append({**r, "r1": sorted(files)[0]})
    return found


def genomes():
    token = ""
    while True:
        page = json.loads(get(f"https://api.ncbi.nlm.nih.gov/datasets/v2/genome/bioproject/{PROJECT}/dataset_report"
                              f"?page_size=1000&filters.assembly_level=complete_genome&page_token={token}"))
        yield from page.get("reports", [])
        token = page.get("next_page_token")
        if not token:
            return


def write(name, rows):
    with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), name), "w", newline="") as f:
        w = csv.DictWriter(f, rows[0].keys(), delimiter="\t", lineterminator="\n")
        w.writeheader()
        w.writerows(rows)


def main():
    runs, found = reads(), {s: {} for s in SPECIES}
    for g in genomes():
        species = " ".join(g["organism"]["organism_name"].split()[:2])
        sample = g["assembly_info"].get("biosample", {}).get("accession")
        if species not in SPECIES or not g["accession"].startswith("GCF_"):
            continue
        need = COVERAGE * int(g["assembly_stats"]["total_sequence_length"])
        enough = [r for r in runs.get(sample, []) if int(r["base_count"] or 0) >= need]
        if enough:
            run = min(enough, key=lambda r: r["run_accession"])
            pairs = int(run["read_count"])
            digits = g["accession"][4:13]
            name = f"{g['accession']}_{g['assembly_info']['assembly_name'].replace(' ', '_')}"
            found[species][sample] = {
                "id": g["organism"]["infraspecific_names"]["strain"].replace(" ", "_"),
                "species": species, "mlst_scheme": SPECIES[species], "biosample": sample,
                "run": run["run_accession"], "pairs": min(pairs, -(-need * pairs // int(run["base_count"]))),
                "r1": run["r1"], "genome": "/".join([digits[:3], digits[3:6], digits[6:], name])}
    rows, held_out = [], []
    for species, samples in found.items():
        order = sorted(samples, key=lambda s: hashlib.sha256(s.encode()).hexdigest())
        print(f"{species}: {len(order)} isolates to choose from")
        rows += [{"batch": i // PER_BATCH + 1, **samples[s]} for i, s in enumerate(order[:BATCHES * PER_BATCH])]
        held_out += [samples[s] for s in order[BATCHES * PER_BATCH:][:HELD_OUT]]
    rows.sort(key=lambda r: r["batch"])
    write("isolates.tsv", rows)
    write("held-out.tsv", held_out)


if __name__ == "__main__":
    main()
