#!/usr/bin/env python3
"""Download the test data into test/data (downloads 140 MB, keeps 30 MB).

Keeps every fifth read pair. The start of each file won't do: these reads are
sorted by where they are in the genome. Files already there are kept.
Needs Python 3.8+ and nothing else.
"""
import gzip
import hashlib
import http.client
import io
import os
import sys
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor

DATA = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data")
ENA = "https://ftp.sra.ebi.ac.uk/vol1/fastq"
RUNS = ["ERR7367919", "ERR7367158", "ERR7375698"]

# SHA-256 of each file's uncompressed contents
SHA256 = {
    "ERR7367158_1.fastq.gz":
        "826b155912fea1614662bc204fb5ccc3aac33f65a9c9099718b228f382d7b467",
    "ERR7367158_2.fastq.gz":
        "59f73757d716871479b146d9b7e2b05579ea6d56f44249ef006e4f09c99da6e4",
    "ERR7367919_1.fastq.gz":
        "dedbe2908bf2b8295b6f183540d7de79e6aa15aba531f8a334ad85b1da1f0e39",
    "ERR7367919_2.fastq.gz":
        "2ed22e4e35d2707ca858a0d5ef29a7c3db45fce432780d136e83da9ee18977c8",
    "ERR7375698_1.fastq.gz":
        "c385472be332668b4eee718147dcf5eead969809d0bf617b5f5b534689cfaee5",
    "ERR7375698_2.fastq.gz":
        "73d37b45ce60e28867dba9a561537cdd4fe784e71cf8ca963a96f46d015bb7ed",
}


def fetch(url):
    """The contents of `url`. ENA breaks off downloads and turns clients away now
    and then, so go on from where it stopped, until six tries in a row bring nothing."""
    data, failures = bytearray(), 0
    while True:
        before = len(data)
        try:
            request = urllib.request.Request(url, headers={"Range": f"bytes={before}-"})
            with urllib.request.urlopen(request, timeout=60) as r:
                if r.status != 206:
                    data.clear()
                size = len(data) + int(r.headers["Content-Length"])
                while chunk := r.read1(1 << 20):
                    data += chunk
            if len(data) == size:
                return bytes(data)
            error = "the connection was closed"
        except (OSError, http.client.HTTPException) as e:
            error = e
        failures = 0 if len(data) > before else failures + 1
        if failures == 6:
            sys.exit(f"Could not download {url}: {error}")
        time.sleep(2 + 10 * failures)


def every_fifth(content):
    with gzip.open(io.BytesIO(content)) as z:
        return b"".join(line for i, line in enumerate(z) if i // 4 % 5 == 0)


def save(name, content):
    """Check `content` and write it gzipped to `name`, whole or not at all."""
    digest = hashlib.sha256(content).hexdigest()
    if SHA256.get(name) != digest:
        sys.exit(f"{name} is not as expected (SHA-256 {digest}). The file may have changed at its source.")
    path = os.path.join(DATA, name)
    with open(path + ".part", "wb") as f, gzip.GzipFile("", "wb", 6, f, mtime=0) as z:
        z.write(content)
    os.replace(path + ".part", path)
    print(f"  {name}", flush=True)


def get(run, mate):
    name = f"{run}_{mate}.fastq.gz"
    if not os.path.exists(os.path.join(DATA, name)):
        save(name, every_fifth(fetch(f"{ENA}/{run[:6]}/00{run[-1]}/{run}/{name}")))


def main():
    print(f"Test data in {DATA}")
    os.makedirs(DATA, exist_ok=True)
    with ThreadPoolExecutor(2) as pool:
        for job in [pool.submit(get, run, mate) for run in RUNS for mate in (1, 2)]:
            job.result()
    print("Done.")


if __name__ == "__main__":
    main()
