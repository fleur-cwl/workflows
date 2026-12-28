#!/usr/bin/env python3
"""Download batches of isolates into data/: get-data.py BATCH ... (or all)

Of each isolate in isolates.tsv, the start of its Illumina reads, for 30x
coverage, and its finished genome: about 130 MB. Files already there are kept.
Also writes data/batch-N.csv, the samplesheet. Needs Python 3.8+ and nothing else.
"""
import csv
import gzip
import hashlib
import io
import os
import sys
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, "data")
GENOME_SIZE = {"ecoli_achtman_4": 5_100_000, "klebsiella": 5_500_000, "saureus": 2_800_000}  # typical of the species
SUMS = os.path.join(HERE, "data.sha256")  # of the uncompressed contents


def known_sums():
    if not os.path.exists(SUMS):
        return {}
    with open(SUMS) as f:
        return {name: digest for digest, name in (line.split() for line in f)}


def first_reads(response, pairs):
    out = io.BytesIO()
    with gzip.open(response) as z:
        for _ in range(4 * pairs):
            line = z.readline()
            if not line:
                raise EOFError("the file is shorter than expected")
            out.write(line)
    return out.getvalue()


def get(name, url, read, sums):
    """Download `url` to data/`name`, whole or not at all. Returns its SHA-256."""
    path = os.path.join(DATA, name)
    if os.path.exists(path):
        if name in sums:
            return sums[name]
        with gzip.open(path) as f:
            return hashlib.sha256(f.read()).hexdigest()
    for attempt in range(4):
        try:
            with urllib.request.urlopen(url, timeout=60) as r:
                content = read(r)
            break
        except (OSError, EOFError) as e:
            if attempt == 3:
                raise RuntimeError(f"Could not download {url}: {e}")
            time.sleep(5 * (attempt + 1))
    digest = hashlib.sha256(content).hexdigest()
    if sums.get(name, digest) != digest:
        raise RuntimeError(f"{name} is not as expected (SHA-256 {digest}). It may have changed at its source.")
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path + ".part", "wb") as f, gzip.GzipFile("", "wb", 4, f, mtime=0) as z:
        z.write(content)
    os.replace(path + ".part", path)
    print(f"  {name}", flush=True)
    return digest


def main():
    with open(os.path.join(HERE, "isolates.tsv")) as f:
        isolates = list(csv.DictReader(f, delimiter="\t"))
    batches = sorted({i["batch"] for i in isolates})
    wanted = batches if sys.argv[1:] == ["all"] else sys.argv[1:]
    if not wanted or set(wanted) - set(batches):
        sys.exit(f"{__doc__}\nBatches: {' '.join(batches)}")
    sums, new, failed = known_sums(), {}, []
    print(f"Data in {DATA}")
    with ThreadPoolExecutor(6) as pool:
        jobs = {}
        for i in (i for i in isolates if i["batch"] in wanted):
            for n in "12":
                url = "https://" + i["r1"].replace("_1.fastq.gz", f"_{n}.fastq.gz")
                name = f"reads/{i['id']}_R{n}.fastq.gz"
                jobs[name] = pool.submit(get, name, url, lambda r, p=int(i["pairs"]): first_reads(r, p), sums)
            url = (f"https://ftp.ncbi.nlm.nih.gov/genomes/all/GCF/{i['genome']}/"
                   f"{os.path.basename(i['genome'])}_genomic.fna.gz")
            name = f"genomes/{i['id']}.fasta.gz"
            jobs[name] = pool.submit(get, name, url, lambda r: gzip.decompress(r.read()), sums)
        for name, job in jobs.items():
            try:
                digest = job.result()
                if name not in sums:
                    new[name] = digest
            except RuntimeError as e:
                failed.append(str(e))
    if new:
        sums.update(new)
        with open(SUMS, "w") as f:
            f.writelines(f"{sums[n]}  {n}\n" for n in sorted(sums))
    if failed:
        sys.exit("\n".join(failed) + "\nRun this again to get the rest.")
    for batch in wanted:
        with open(os.path.join(DATA, f"batch-{batch}.csv"), "w") as f:
            f.write("id,r1,r2,reference,genome_size,mlst_scheme\n")
            for i in (i for i in isolates if i["batch"] == batch):
                n = i["id"]
                f.write(f"{n},reads/{n}_R1.fastq.gz,reads/{n}_R2.fastq.gz,genomes/{n}.fasta.gz,"
                        f"{GENOME_SIZE[i['mlst_scheme']]},{i['mlst_scheme']}\n")
    print("Done.")


if __name__ == "__main__":
    main()
