#!/usr/bin/env python3
"""Download the test data into test/data (about 200 MB, kept).

Only the start of each read file is downloaded. Files already there are kept.
Needs Python 3.8+ and nothing else.
"""
import gzip
import hashlib
import io
import os
import sys
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor

DATA = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data")

ENA = "https://ftp.sra.ebi.ac.uk/vol1/fastq"
READS = {  # file: read pairs to keep (30x coverage), source
    "ecoli_R1": (465_000, f"{ENA}/SRR386/071/SRR38629071/SRR38629071_1.fastq.gz"),
    "ecoli_R2": (465_000, f"{ENA}/SRR386/071/SRR38629071/SRR38629071_2.fastq.gz"),
    "klebsiella_R1": (580_000, f"{ENA}/SRR113/094/SRR11308094/SRR11308094_1.fastq.gz"),
    "klebsiella_R2": (580_000, f"{ENA}/SRR113/094/SRR11308094/SRR11308094_2.fastq.gz"),
}

# The finished genomes of the same strains
NCBI = "https://ftp.ncbi.nlm.nih.gov/genomes/all/GCF"
GENOMES = {
    "ecoli": "000/005/845/GCF_000005845.2_ASM584v2",
    "klebsiella": "000/364/385/GCF_000364385.3_ASM36438v3",
}

# SHA-256 of each file's uncompressed contents
SHA256 = {
    "genomes/ecoli.fasta.gz":
        "53bb6a51b6e92139ced1e38f74b7938781027c52200922ff03718c2237d23bb4",
    "genomes/klebsiella.fasta.gz":
        "09daf5ed0792910798be0570c72fd0e56468eaeecb7bcc3eea63a4af4cc948ea",
    "reads/ecoli_R1.fastq.gz":
        "36449856ce5ebfa8ca0ca5bf314ad8d2d37277800e554a71ee4e1796c8349955",
    "reads/ecoli_R2.fastq.gz":
        "68944bf0ad891a37300211ea58d1490faa18dc57dfdac0b5d67834dac4a241bc",
    "reads/klebsiella_R1.fastq.gz":
        "a3a010d1a7afea4c045a9b2e540c6ba4da506ed7b9798b7bb35ba5e99fa41d24",
    "reads/klebsiella_R2.fastq.gz":
        "68ea524a3c4548201152b07aa8d99ee1442891ddfc69c0abfcc20a13fcaca331",
}


def fetch(url, read):
    """read(response) of `url`, trying up to three times."""
    for attempt in range(3):
        try:
            with urllib.request.urlopen(url, timeout=60) as r:
                return read(r)
        except (OSError, EOFError) as e:
            if attempt == 2:
                sys.exit(f"Could not download {url}: {e}")
            time.sleep(5 * (attempt + 1))


def save(name, content):
    """Check `content` and write it gzipped to `name`, whole or not at all."""
    digest = hashlib.sha256(content).hexdigest()
    if SHA256.get(name) != digest:
        sys.exit(f"{name} is not as expected (SHA-256 {digest}). The file may have changed at its source.")
    path = os.path.join(DATA, name)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path + ".part", "wb") as f, gzip.GzipFile("", "wb", 6, f, mtime=0) as z:
        z.write(content)
    os.replace(path + ".part", path)
    print(f"  {name}", flush=True)


def missing(name):
    return not os.path.exists(os.path.join(DATA, name))


def first_reads(response, pairs):
    out = io.BytesIO()
    with gzip.open(response) as z:
        for _ in range(4 * pairs):
            line = z.readline()
            if not line:
                raise EOFError("the file is shorter than expected")
            out.write(line)
    return out.getvalue()


def get_reads(name, pairs, url):
    name = f"reads/{name}.fastq.gz"
    if missing(name):
        save(name, fetch(url, lambda r: first_reads(r, pairs)))


def get_genome(name, folder):
    name = f"genomes/{name}.fasta.gz"
    if missing(name):
        url = f"{NCBI}/{folder}/{os.path.basename(folder)}_genomic.fna.gz"
        save(name, gzip.decompress(fetch(url, lambda r: r.read())))


def main():
    print(f"Test data in {DATA}")
    with ThreadPoolExecutor(4) as pool:
        jobs = [pool.submit(get_reads, n, *r) for n, r in READS.items()]
        jobs += [pool.submit(get_genome, *g) for g in GENOMES.items()]
        for job in jobs:
            job.result()
    print("Done.")


if __name__ == "__main__":
    main()
