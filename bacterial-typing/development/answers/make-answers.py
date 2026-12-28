#!/usr/bin/env python3
"""Make the known answers from the finished genomes: make-answers.py RESULTS

RESULTS is the --outdir of find-genes.cwl. Writes, beside this script:

  types.tsv       the sequence type of each genome. Its alleles are looked up
                  here, by exact match with those of PubMLST and Institut Pasteur
  genes.tsv       the resistance genes that AMRFinderPlus found in it
  gene-names.tsv  how the names of genes are related, from NCBI's Reference Gene
                  Hierarchy, of the same version: given with --hierarchy

Needs Python 3.8+ and nothing else.
"""
import argparse
import csv
import gzip
import io
import os
import re
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
SCHEMES = {
    "ecoli_achtman_4": "https://rest.pubmlst.org/db/pubmlst_escherichia_seqdef",
    "saureus": "https://rest.pubmlst.org/db/pubmlst_saureus_seqdef",
    "klebsiella": "https://bigsdb.pasteur.fr/api/db/pubmlst_klebsiella_seqdef",
}


def get(url):
    with urllib.request.urlopen(url, timeout=120) as r:
        return r.read().decode()


def fasta(text):
    for record in text.split(">")[1:]:
        head, _, sequence = record.partition("\n")
        yield head.split()[0], re.sub(r"\s", "", sequence).upper()


def load_scheme(url):
    """({locus: {allele: sequence}}, {alleles: ST})"""
    profiles = list(csv.reader(io.StringIO(get(f"{url}/schemes/1/profiles_csv")), delimiter="\t"))
    loci = profiles[0][1:8]
    alleles = {locus: {name.rsplit("_", 1)[1]: seq for name, seq in
                       fasta(get(f"{url}/loci/{locus}/alleles_fasta"))} for locus in loci}
    return alleles, {tuple(p[1:8]): p[0] for p in profiles[1:]}


def present(known, text):
    """The alleles that are in the text. Many start alike, so look for each start once."""
    starts, found = {}, []
    for allele, sequence in known.items():
        starts.setdefault(sequence[:20], []).append((allele, sequence))
    for start, alleles in starts.items():
        at = text.find(start)
        while at >= 0:
            found += [a for a, s in alleles if text.startswith(s, at)]
            at = text.find(start, at + 1)
    return sorted(set(found), key=int)


def sequence_type(genome, alleles, profiles):
    """(ST or "-", the alleles). A gene may be on either strand, or across the
    end of a circular sequence."""
    text = "".join(f"N{s}{s[:1000]}" for _, s in fasta(genome))
    text += "N" + text[::-1].translate(str.maketrans("ACGT", "TGCA"))
    found = {locus: present(known, text) for locus, known in alleles.items()}
    names = [f"{locus}({','.join(a) or '-'})" for locus, a in found.items()]
    unique = tuple(a[0] if len(a) == 1 else None for a in found.values())
    return profiles.get(unique, "-"), " ".join(names)


def read_tsv(path):
    with open(path, newline="") as f:
        return list(csv.DictReader(f, delimiter="\t"))


def write_tsv(name, header, rows):
    with open(os.path.join(HERE, name), "w", newline="") as f:
        w = csv.writer(f, delimiter="\t", lineterminator="\n")
        w.writerow(header)
        w.writerows(rows)


def main():
    p = argparse.ArgumentParser()
    p.add_argument("results")
    p.add_argument("--hierarchy", help="ReferenceGeneHierarchy.txt, to write gene-names.tsv")
    a = p.parse_args()
    isolates = read_tsv(os.path.join(HERE, "..", "isolates.tsv"))

    schemes, types, genes = {}, [], []
    for i in isolates:
        scheme = i["mlst_scheme"]
        if scheme not in schemes:
            schemes[scheme] = load_scheme(SCHEMES[scheme])
        with gzip.open(os.path.join(HERE, "..", "data", "genomes", f"{i['id']}.fasta.gz"), "rt") as f:
            types.append([i["id"], scheme, *sequence_type(f.read(), *schemes[scheme])])
        for g in read_tsv(os.path.join(a.results, f"{i['id']}.tsv")):
            if (g["Type"], g["Subtype"]) == ("AMR", "AMR"):
                genes.append([i["id"], g["Element symbol"], g["Hierarchy node"], g["Scope"], g["Contig id"], g["Method"],
                              g["% Coverage of reference"], g["% Identity to reference"]])
    write_tsv("types.tsv", ["sample", "mlst_scheme", "sequence_type", "alleles"], types)
    write_tsv("genes.tsv", ["sample", "gene", "node", "scope", "contig", "method", "coverage", "identity"], sorted(genes))
    if a.hierarchy:
        write_tsv("gene-names.tsv", ["name", "broader", "symbol", "allele"],
                  [[n["node_id"], n["parent_node_id"], n["symbol"], n["allele"]]
                   for n in read_tsv(a.hierarchy) if n["type"] == "AMR"])


if __name__ == "__main__":
    main()
