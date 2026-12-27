#!/usr/bin/env python3
"""Download the test data into test/data (about 110 MB, kept).

Only the start of each read file is downloaded: the full files are 2 to 6.5 GB
per sample. Files already there are kept. Needs Python 3.8+ and nothing else.
"""
import gzip
import hashlib
import io
import os
import sys
import time
import urllib.request
import zipfile
from concurrent.futures import ThreadPoolExecutor

DATA = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data")
PAIRS = 250_000  # read pairs per sample

ENA = "https://ftp.sra.ebi.ac.uk/vol1/fastq"
READS = {
    "even_R1": f"{ENA}/ERR298/003/ERR2984773/ERR2984773_1.fastq.gz",
    "even_R2": f"{ENA}/ERR298/003/ERR2984773/ERR2984773_2.fastq.gz",
    "log_R1": f"{ENA}/ERR293/005/ERR2935805/ERR2935805_1.fastq.gz",
    "log_R2": f"{ENA}/ERR293/005/ERR2935805/ERR2935805_2.fastq.gz",
}

# The genomes of the strains in the mock communities
ZYMO = "https://s3.amazonaws.com/zymo-files/BioPool/ZymoBIOMICS.STD.refseq.v2.zip"

# Related species that are not in them
NCBI = "https://ftp.ncbi.nlm.nih.gov/genomes/all/GCF"
DECOYS = {
    "Bacillus_velezensis": "000/015/785/GCF_000015785.2_ASM1578v2",
    "Enterococcus_faecium": "009/734/005/GCF_009734005.1_ASM973400v2",
    "Escherichia_fergusonii": "020/097/475/GCF_020097475.1_ASM2009747v1",
    "Klebsiella_pneumoniae": "000/240/185/GCF_000240185.1_ASM24018v2",
    "Listeria_innocua": "028/596/125/GCF_028596125.1_ASM2859612v1",
    "Staphylococcus_epidermidis": "006/094/375/GCF_006094375.1_ASM609437v1",
}

# SHA-256 of each file's uncompressed contents
SHA256 = {
    "reads/even_R1.fastq.gz":
        "3f7b3e3ba0f8185302c70787cd65f983fbd9a3bc90cdbf026787bd0db08c9bf2",
    "reads/even_R2.fastq.gz":
        "f85f2c5b68c45cc8df5b51cf739179072b623f8c0de4c67398c31e445d8e86e5",
    "reads/log_R1.fastq.gz":
        "561761f4420dab6b43d18cc973b670efb9561213f9a166e041867ff73341e50f",
    "reads/log_R2.fastq.gz":
        "4c86b57e8615beec09684a10bba491d064580aaa28f665e51589a2e1cdf2d848",
    "genomes/Bacillus_subtilis.fasta.gz":
        "a36a7402214516b13894dd8677fcc6fda2401d1a18d69250515d1794de26206e",
    "genomes/Cryptococcus_neoformans.fasta.gz":
        "67f6d0a30f2c623103f995406ef5188df792776fe33a28ebc86a740070fb3e7a",
    "genomes/Enterococcus_faecalis.fasta.gz":
        "3b5cc21f0039f4465bf462291077c3b2dc719737acbfa5bbe8d8745ba773b176",
    "genomes/Escherichia_coli.fasta.gz":
        "e9c586a6f98b8588aaf1f5312f86305e176e5833a8702ee3987e7f526be57d8c",
    "genomes/Lactobacillus_fermentum.fasta.gz":
        "a345f911ca587b2d862ab8ca2b90e7ab6d4ca083add017fa64aea2fa63a4a215",
    "genomes/Listeria_monocytogenes.fasta.gz":
        "f3e8cb85668bb67f272b1f09e24b8754b3d6173e4d717841db94c18b46c00734",
    "genomes/Pseudomonas_aeruginosa.fasta.gz":
        "4cb457ddf77ae74a1fe3bfa73399800f4260ede8f246f81abaaaa00794450c28",
    "genomes/Saccharomyces_cerevisiae.fasta.gz":
        "bc02f6bd3ec9be76240807a6b5fe2ee496c211b780637080dae8ff23ea356b86",
    "genomes/Salmonella_enterica.fasta.gz":
        "4be2aa43eaa701baff572abd026e60b23442be477655260159b52c64780bfb45",
    "genomes/Staphylococcus_aureus.fasta.gz":
        "354ade7f0af19e57b156289f5f9c8afeef1e7a57dd4beaf58a9228e524db4b8f",
    "genomes/Bacillus_velezensis.fasta.gz":
        "9b4f61a882092508b482aaf8cff94ccd6f5b7fddf9d9912c9ff8aa6cebd2b5df",
    "genomes/Enterococcus_faecium.fasta.gz":
        "b2aeb7e7034ce9ea6da5212a37ddb8516672a06cc7f8641dd37bea8798163d01",
    "genomes/Escherichia_fergusonii.fasta.gz":
        "16aa28a6d09c5266a2dc80d59ba8e1da603f0a2b4bf73aa10dd6104dab9e0c71",
    "genomes/Klebsiella_pneumoniae.fasta.gz":
        "9528cd6940c58fae4b812a4af1a4c57f0db66f00b5ba3d60e0bb14609f423b8f",
    "genomes/Listeria_innocua.fasta.gz":
        "c599d76d61f7404bef0fc4058015a78d6fa8515ef01bab9687bf6c62ddbd8670",
    "genomes/Staphylococcus_epidermidis.fasta.gz":
        "b4feaf440f5dd7038ccec84c54c4b5f1ccc26b58093b3c027de9b476d3536964",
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


def first_reads(response):
    out = io.BytesIO()
    with gzip.open(response) as z:
        for _ in range(4 * PAIRS):
            line = z.readline()
            if not line:
                raise EOFError("the file is shorter than expected")
            out.write(line)
    return out.getvalue()


def main():
    print(f"Test data in {DATA}")
    with ThreadPoolExecutor(4) as pool:
        jobs = [pool.submit(get_reads, *r) for r in READS.items()]
        jobs += [pool.submit(get_zymo)]
        jobs += [pool.submit(get_decoy, *d) for d in DECOYS.items()]
        for job in jobs:
            job.result()
    print("Done.")


def get_reads(sample, url):
    name = f"reads/{sample}.fastq.gz"
    if missing(name):
        save(name, fetch(url, first_reads))


def get_zymo():
    zymo = [n for n in SHA256 if n.startswith("genomes/") and n[8:].split(".")[0] not in DECOYS]
    if not zymo or any(map(missing, zymo)):
        bundle = zipfile.ZipFile(io.BytesIO(fetch(ZYMO, lambda r: r.read())))
        for entry in sorted(bundle.namelist()):
            if "/Genomes/" in entry and entry.endswith("_genome.fasta"):
                species = "_".join(os.path.basename(entry).split("_")[:2])
                name = f"genomes/{species}.fasta.gz"
                if missing(name):
                    save(name, bundle.read(entry))


def get_decoy(species, folder):
    name = f"genomes/{species}.fasta.gz"
    if missing(name):
        url = f"{NCBI}/{folder}/{os.path.basename(folder)}_genomic.fna.gz"
        save(name, gzip.decompress(fetch(url, lambda r: r.read())))


if __name__ == "__main__":
    main()
