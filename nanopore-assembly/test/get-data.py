#!/usr/bin/env python3
"""Download the test data into test/data (about 500 MB, kept).

Only the start of each read file is downloaded. Files already there are kept.
Needs Python 3.8+ and nothing else.
"""
import gzip
import hashlib
import os
import sys
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor

DATA = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data")

ENA = "https://ftp.sra.ebi.ac.uk/vol1/fastq"
READS = {  # file: reads to keep, source
    "nanopore": (100_000, f"{ENA}/SRR232/059/SRR23290059/SRR23290059_1.fastq.gz"),
    "illumina_R1": (580_000, f"{ENA}/SRR113/094/SRR11308094/SRR11308094_1.fastq.gz"),
    "illumina_R2": (580_000, f"{ENA}/SRR113/094/SRR11308094/SRR11308094_2.fastq.gz"),
}

# The finished genome of the same strain
GENOME = ("https://ftp.ncbi.nlm.nih.gov/genomes/all/GCF/000/364/385/GCF_000364385.3_ASM36438v3/"
          "GCF_000364385.3_ASM36438v3_genomic.fna.gz")

# SHA-256 of each file's uncompressed contents
SHA256 = {
    "nanopore": "33093e03e1d2e1f07486233ebfe2f91e8079f971771b47060feed41bc1ff621c",
    "illumina_R1": "a3a010d1a7afea4c045a9b2e540c6ba4da506ed7b9798b7bb35ba5e99fa41d24",
    "illumina_R2": "68ea524a3c4548201152b07aa8d99ee1442891ddfc69c0abfcc20a13fcaca331",
    "genome": "09daf5ed0792910798be0570c72fd0e56468eaeecb7bcc3eea63a4af4cc948ea",
}


def download(name, url, path, reads=None):
    """Write the start of `url` (its first `reads` reads, or all of it) gzipped
    to `path`, whole and checked or not at all. Tries up to three times."""
    if os.path.exists(path):
        return
    for attempt in range(3):
        digest, lines = hashlib.sha256(), 0
        try:
            with urllib.request.urlopen(url, timeout=60) as r, gzip.open(r) as z, \
                    open(path + ".part", "wb") as f, gzip.GzipFile("", "wb", 6, f, mtime=0) as out:
                for line in z:
                    digest.update(line)
                    out.write(line)
                    lines += 1
                    if reads and lines == 4 * reads:
                        break
            if reads and lines < 4 * reads:
                raise EOFError("the file is shorter than expected")
            break
        except (OSError, EOFError) as e:
            if attempt == 2:
                sys.exit(f"Could not download {url}: {e}")
            time.sleep(5 * (attempt + 1))
    if digest.hexdigest() != SHA256[name]:
        sys.exit(f"{url} is not as expected (SHA-256 {digest.hexdigest()}). "
                 "The file may have changed at its source.")
    os.replace(path + ".part", path)
    print(f"  {os.path.basename(path)}", flush=True)


def main():
    print(f"Test data in {DATA}")
    os.makedirs(DATA, exist_ok=True)
    with ThreadPoolExecutor(4) as pool:
        jobs = [pool.submit(download, n, url, os.path.join(DATA, f"{n}.fastq.gz"), reads)
                for n, (reads, url) in READS.items()]
        jobs.append(pool.submit(download, "genome", GENOME, os.path.join(DATA, "genome.fasta.gz")))
        for job in jobs:
            job.result()
    print("Done.")


if __name__ == "__main__":
    main()
