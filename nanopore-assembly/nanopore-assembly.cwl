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
    out: [assembly, graph, fastplong_report, fastp_report, quast_report, quast, mlst, mlst_log, resistance, plasmids]

  summarize:
    run: tools/summarize-assemblies.cwl
    in:
      samples: samples
      ids: {valueFrom: "$(inputs.samples.map(function (s) { return s.id; }))"}
      assemblies: isolate/assembly
      quast: isolate/quast
      mlst: isolate/mlst
      mlst_logs: isolate/mlst_log
      resistance: isolate/resistance
      plasmids: isolate/plasmids
    out: [summary, contigs, genes]

outputs:
  summary:
    type: File
    doc: One row per isolate, with its sequence type and assembly statistics.
    outputSource: summarize/summary
  contigs:
    type: File
    doc: One row per contig, with the plasmid types and resistance genes on it.
    outputSource: summarize/contigs
  genes:
    type: File
    doc: Resistance genes and plasmid types found.
    outputSource: summarize/genes
  assemblies:
    type: File[]
    outputSource: isolate/assembly
  assembly_graphs:
    type: File[]
    doc: Assembly graphs, to view with Bandage.
    outputSource: isolate/graph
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
