cwlVersion: v1.2
class: Workflow
label: Nanopore bacterial assembly
doc: |
  Trims the reads of bacterial isolates (fastplong, fastp), assembles them
  (dragonflye), checks the assemblies (QUAST), and finds their sequence types
  (mlst), and which resistance genes and plasmid types are on which contig (abricate).

$namespaces:
  fleur: https://github.com/fleur-cwl/fleur#

requirements:
  ScatterFeatureRequirement: {}
  SubworkflowFeatureRequirement: {}
  StepInputExpressionRequirement: {}
  InlineJavascriptRequirement: {}

inputs:
  samples:
    doc: The isolates, with Nanopore reads, and Illumina reads if there are any.
    type:
      type: array
      items:
        type: record
        name: sample
        fields:
          id: {type: string, doc: Unique sample name.}
          reads: {type: File, doc: FASTQ file of the Nanopore reads.}
          r1: {type: File?, doc: FASTQ file of the first Illumina reads of each pair.}
          r2: {type: File?, doc: FASTQ file of the second Illumina reads of each pair.}
          reference: {type: File?, doc: A finished genome (FASTA) to compare the assembly with.}
          genome_size: {type: int?, doc: 'Expected size of the genome in bases, such as 5500000. Needed for the quality checks.'}
          mlst_scheme: {type: string?, doc: 'MLST scheme, such as klebsiella. Detected if left out.'}
  high_quality:
    type: boolean
    default: false
    doc: The Nanopore reads have less than 5% errors.
  medaka_model:
    type: string?
    doc: |
      Polish with Medaka too, with the model for the flow cell and basecaller,
      such as r1041_e82_400bps_sup_v4.3.0.
  resistance_database:
    type: string
    default: ncbi
    doc: The abricate database of resistance genes, such as ncbi, resfinder or card.
  min_depth:
    type: float
    default: 20
    doc: Isolates with less depth of Nanopore reads than this after trimming fail, and aren't assembled.
  warn_depth:
    type: float
    default: 50
    doc: Isolates with less depth of Nanopore reads than this after trimming get a warning.
  warn_short_depth:
    type: float
    default: 25
    doc: Isolates with Illumina reads, but with less depth of them than this after trimming, get a warning.
  min_length:
    type: float
    default: 80
    doc: Assemblies shorter than this % of the genome size fail, and aren't typed.
  max_length:
    type: float
    default: 120
    doc: Assemblies longer than this % of the genome size fail, and aren't typed.
  warn_contigs:
    type: int
    default: 50
    doc: Assemblies of more contigs than this get a warning.

steps:
  isolate:
    run: isolate.cwl
    scatter: sample
    fleur:tag: $(inputs.sample.id)
    in:
      sample: samples
      high_quality: high_quality
      medaka_model: medaka_model
      resistance_database: resistance_database
      min_depth: min_depth
      warn_depth: warn_depth
      warn_short_depth: warn_short_depth
      min_length: min_length
      max_length: max_length
      warn_contigs: warn_contigs
    out: [summary, contigs, genes, assembly, graph, fastplong_report, fastp_report, quast_report]

  combine_summaries:
    run: ../bacterial-typing/tools/combine-tables.cwl
    in: {tables: isolate/summary, name: {default: summary.tsv}}
    out: [table]

  combine_contigs:
    run: ../bacterial-typing/tools/combine-tables.cwl
    in: {tables: isolate/contigs, name: {default: contigs.tsv}}
    out: [table]

  combine_genes:
    run: ../bacterial-typing/tools/combine-tables.cwl
    in: {tables: isolate/genes, name: {default: genes.tsv}}
    out: [table]

outputs:
  summary:
    type: File
    doc: One row per isolate, with its quality, sequence type and assembly statistics.
    outputSource: combine_summaries/table
  contigs:
    type: File
    doc: One row per contig, with the plasmid types and resistance genes on it.
    outputSource: combine_contigs/table
  genes:
    type: File
    doc: Resistance genes and plasmid types found.
    outputSource: combine_genes/table
  assemblies:
    type: File[]
    outputSource: isolate/assembly
    pickValue: all_non_null
  assembly_graphs:
    type: File[]
    doc: Assembly graphs, to view with Bandage.
    outputSource: isolate/graph
    pickValue: all_non_null
  fastplong_reports:
    type: File[]
    doc: The Nanopore reads, before and after trimming.
    outputSource: isolate/fastplong_report
  fastp_reports:
    type: File[]
    doc: The Illumina reads, for the samples that have them.
    outputSource: isolate/fastp_report
    pickValue: all_non_null
  quast_reports:
    type: File[]
    outputSource: isolate/quast_report
    pickValue: all_non_null
