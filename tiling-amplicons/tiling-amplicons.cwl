cwlVersion: v1.2
class: Workflow
label: Consensus genomes from tiling amplicons
doc: |
  Makes consensus genomes of viruses from Illumina reads of overlapping PCR
  products (tiling amplicons, such as ARTIC's). Trims the reads (fastp), maps them
  to the reference (BWA-MEM2), clips off the primers (align_trim), finds differences
  from the reference (freebayes), and applies them (bcftools). A simplified version
  of the Illumina part of https://github.com/artic-network/amplicon-nf.

$namespaces:
  fleur: https://github.com/fleur-cwl/fleur#

requirements:
  ScatterFeatureRequirement: {}
  SubworkflowFeatureRequirement: {}
  StepInputExpressionRequirement: {}
  InlineJavascriptRequirement: {}

inputs:
  samples:
    doc: The samples, with paired-end Illumina reads.
    type:
      type: array
      items:
        type: record
        name: sample
        fields:
          id: {type: string, doc: Unique sample name.}
          r1: {type: File, doc: FASTQ file of the first reads of each pair.}
          r2: {type: File, doc: FASTQ file of the second reads of each pair.}
  scheme:
    type: string?
    doc: |
      The primer scheme, such as artic-sars-cov-2/400/v5.4.2. See
      https://labs.primalscheme.com for the names.
  primers:
    type: File?
    doc: Your own primer scheme instead, as a primer.bed file. Needs a reference too.
  reference:
    type: File?
    doc: The genome that your own primers are on (FASTA).
  depth:
    type: int
    default: 200
    doc: Read pairs to use of each amplicon at most; 0 = all.
  min_mapping_quality:
    type: int
    default: 20
    doc: Leave out reads that map with less certainty (mapping quality).
  primer_distance:
    type: int
    default: 35
    doc: How many bases from a primer's end a read may start and still be of that primer.
  min_depth:
    type: int
    default: 20
    doc: Positions with fewer reads become N in the consensus genome.
  min_frequency:
    type: float
    default: 0.2
    doc: Ignore bases in a smaller share of the reads.
  fixed_frequency:
    type: float
    default: 0.8
    doc: Bases in a larger share of the reads replace the reference; those in between make a mixed position, such as Y for C or T.
  min_strand_frequency:
    type: float
    default: 0.05
    doc: A mixed position needs both bases in at least this share of the forward reads and of the reverse reads; 0 = don't check.
  min_covered:
    type: float
    default: 50
    doc: Samples with less % of the genome covered fail.
  warn_covered:
    type: float
    default: 90
    doc: Samples with less % of the genome covered get a warning.

steps:
  get_scheme:
    run: tools/get-scheme.cwl
    in: {scheme: scheme, primers: primers, reference: reference}
    out: [primer_bed, reference_fasta]

  index_reference:
    run: https://raw.githubusercontent.com/common-workflow-library/bio-cwl-tools/810495363e06f80529633389ec25f8bb6b961844/bwa/BWA-Mem2-index.cwl
    in: {sequences: get_scheme/reference_fasta}
    out: [indexed_sequences]

  sample:
    run: sample.cwl
    scatter: sample
    fleur:tag: $(inputs.sample.id)
    in:
      sample: samples
      primer_bed: get_scheme/primer_bed
      reference: index_reference/indexed_sequences
      depth: depth
      min_mapping_quality: min_mapping_quality
      primer_distance: primer_distance
      min_depth: min_depth
      min_frequency: min_frequency
      fixed_frequency: fixed_frequency
      min_strand_frequency: min_strand_frequency
      min_covered: min_covered
      warn_covered: warn_covered
    out: [summary, variants, amplicons, consensus, vcf, mapped_reads, fastp_report]

  combine_summaries:
    run: ../bacterial-typing/tools/combine-tables.cwl
    in: {tables: sample/summary, name: {default: summary.tsv}}
    out: [table]

  combine_variants:
    run: ../bacterial-typing/tools/combine-tables.cwl
    in: {tables: sample/variants, name: {default: variants.tsv}}
    out: [table]

  combine_amplicons:
    run: ../bacterial-typing/tools/combine-tables.cwl
    in: {tables: sample/amplicons, name: {default: amplicons.tsv}}
    out: [table]

  combine_genomes:
    run: tools/combine-genomes.cwl
    in:
      genomes: {source: sample/consensus, pickValue: all_non_null}
    out: [combined]

outputs:
  summary:
    type: File
    doc: One row per sample, with its quality and counts.
    outputSource: combine_summaries/table
  variants:
    type: File
    doc: The differences from the reference.
    outputSource: combine_variants/table
  amplicons:
    type: File
    doc: The number of read pairs of each amplicon.
    outputSource: combine_amplicons/table
  genomes:
    type: File
    doc: The consensus genomes of all the samples, in one FASTA file.
    outputSource: combine_genomes/combined
  consensus:
    type: File[]
    outputSource: sample/consensus
    pickValue: all_non_null
  vcfs:
    type: File[]
    doc: The variants in the consensus genomes.
    outputSource: sample/vcf
    pickValue: all_non_null
  mapped_reads:
    type: File[]
    secondaryFiles: [.bai]
    doc: The reads that the genomes are from, without primers, to view with IGV.
    outputSource: sample/mapped_reads
    pickValue: all_non_null
  fastp_reports:
    type: File[]
    outputSource: sample/fastp_report
