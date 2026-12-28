#!/usr/bin/env python3
"""Put a primer scheme in primer.bed and reference.fasta, ready to use.

The scheme is either one of https://github.com/quick-lab/primerschemes, by its
name, such as artic-sars-cov-2/400/v4.0.0, or two files of your own.
"""
import argparse
import hashlib
import json
import re
import sys
import time
import urllib.error
import urllib.request

# A fixed version of the repository, so that a scheme is always the same
SCHEMES = "https://raw.githubusercontent.com/quick-lab/primerschemes/edf336048fa6819cc0a47d0083b4d3b475c79af0/primerschemes"


def download(scheme, name):
    url = f"{SCHEMES}/{scheme}/{name}"
    for attempt in range(4):
        try:
            with urllib.request.urlopen(url, timeout=60) as r:
                return r.read()
        except OSError as e:
            if getattr(e, "code", None) == 404:
                sys.exit(f"There is no primer scheme {scheme}. See https://labs.primalscheme.com for their names.")
            if attempt == 3:
                sys.exit(f"Could not download {url}: {e}")
            time.sleep(5 * (attempt + 1))


def named_scheme(scheme):
    if not re.fullmatch(r"[\w.-]+/\d+/v[\w.-]+", scheme):
        sys.exit(f"A primer scheme is written as name/amplicon size/version, such as artic-sars-cov-2/400/v4.0.0, not {scheme}")
    info = json.loads(download(scheme, "info.json"))
    files = []
    for name, md5 in [("primer.bed", "primer_bed_md5"), ("reference.fasta", "reference_fasta_md5")]:
        content = download(scheme, name)
        if hashlib.md5(content).hexdigest() != info[md5]:
            sys.exit(f"{name} of {scheme} doesn't have the checksum in its info.json")
        files.append(content.decode())
    return files


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--scheme")
    p.add_argument("--primers")
    p.add_argument("--reference")
    a = p.parse_args()
    if a.primers and a.reference and not a.scheme:
        with open(a.primers) as f, open(a.reference) as g:
            primers, reference = f.read(), g.read()
    elif a.scheme and not (a.primers or a.reference):
        primers, reference = named_scheme(a.scheme)
    else:
        sys.exit("Give either the name of a primer scheme, or both a file of primers and a reference")

    names = {line[1:].split()[0] for line in reference.splitlines() if line.startswith(">")}
    unknown = {line.split()[0] for line in primers.splitlines() if line.strip() and line[0] != "#"} - names
    if unknown:
        sys.exit(f"The primers are on {', '.join(sorted(unknown))}, which the reference doesn't have")

    with open("primer.bed", "w") as f:
        f.write(primers)
    # freebayes doesn't take ambiguous bases, such as R for A or G
    with open("reference.fasta", "w") as f:
        for line in reference.splitlines():
            print(line if line.startswith(">") else re.sub("[^ACGT]", "N", line.upper()), file=f)


if __name__ == "__main__":
    main()
