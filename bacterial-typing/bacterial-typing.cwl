cwlVersion: v1.2
class: Workflow
label: Bacterial assembly and typing
doc: |
  Assembles the short reads of bacterial isolates (fastp, shovill), checks the
  assemblies (QUAST), and finds their sequence types (mlst), and resistance
  genes and plasmid types (abricate). Isolates with too few reads or an assembly
  of the wrong length are listed as failed, and not typed.

$namespaces:
  fleur: https://github.com/fleur-cwl/fleur#

requirements:
  ScatterFeatureRequirement: {}
  SubworkflowFeatureRequirement: {}
  StepInputExpressionRequirement: {}
  InlineJavascriptRequirement: {}

inputs:
  samples:
    doc: The isolates, with paired-end Illumina reads.
    type:
      type: array
      items:
        type: record
        name: sample
        fields:
          id: {type: string, doc: Unique sample name.}
          r1: {type: File, doc: FASTQ file of the first reads of each pair.}
          r2: {type: File, doc: FASTQ file of the second reads of each pair.}
          reference: {type: File?, doc: A finished genome (FASTA) to compare the assembly with.}
          genome_size: {type: int?, doc: 'Expected size of the genome in bases, such as 5500000. Needed for the quality checks.'}
          mlst_scheme: {type: string?, doc: 'MLST scheme, such as klebsiella. Detected if left out.'}
  resistance_database:
    type: string
    default: ncbi
    doc: The abricate database of resistance genes, such as ncbi, resfinder or card.
  min_depth:
    type: float
    default: 15
    doc: Isolates with less depth than this after trimming fail, and aren't assembled.
  warn_depth:
    type: float
    default: 25
    doc: Isolates with less depth than this after trimming get a warning.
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
    default: 500
    doc: Assemblies of more contigs than this get a warning.

steps:
  isolate:
    run: isolate.cwl
    scatter: sample
    fleur:tag: $(inputs.sample.id)
    in:
      sample: samples
      resistance_database: resistance_database
      min_depth: min_depth
      warn_depth: warn_depth
      min_length: min_length
      max_length: max_length
      warn_contigs: warn_contigs
    out: [summary, genes, assembly, graph, fastp_report, quast_report]

  combine_summaries:
    run: tools/combine-tables.cwl
    in: {tables: isolate/summary, name: {default: summary.tsv}}
    out: [table]

  combine_genes:
    run: tools/combine-tables.cwl
    in: {tables: isolate/genes, name: {default: genes.tsv}}
    out: [table]

outputs:
  summary:
    type: File
    doc: One row per isolate, with its quality, sequence type and assembly statistics.
    outputSource: combine_summaries/table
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
  fastp_reports:
    type: File[]
    outputSource: isolate/fastp_report
  quast_reports:
    type: File[]
    outputSource: isolate/quast_report
    pickValue: all_non_null
