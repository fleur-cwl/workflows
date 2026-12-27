cwlVersion: v1.2
class: Workflow
label: Bacterial assembly and typing
doc: |
  Assembles the short reads of bacterial isolates (fastp, shovill), checks the
  assemblies (QUAST), and finds their sequence types (mlst), and resistance
  genes and plasmid types (abricate).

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
          mlst_scheme: {type: string?, doc: 'MLST scheme, such as klebsiella. Detected if left out.'}
  resistance_database:
    type: string
    default: ncbi
    doc: The abricate database of resistance genes, such as ncbi, resfinder or card.

steps:
  isolate:
    run: isolate.cwl
    scatter: sample
    fleur:tag: $(inputs.sample.id)
    in: {sample: samples, resistance_database: resistance_database}
    out: [assembly, graph, fastp_report, quast_report, quast, mlst, mlst_log, resistance, plasmids]

  summarize:
    run: tools/summarize-isolates.cwl
    in:
      samples: samples
      ids: {valueFrom: "$(inputs.samples.map(function (s) { return s.id; }))"}
      quast: isolate/quast
      mlst: isolate/mlst
      mlst_logs: isolate/mlst_log
      resistance: isolate/resistance
      plasmids: isolate/plasmids
    out: [summary, genes]

outputs:
  summary:
    type: File
    doc: One row per isolate, with its sequence type and assembly statistics.
    outputSource: summarize/summary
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
  fastp_reports:
    type: File[]
    outputSource: isolate/fastp_report
  quast_reports:
    type: File[]
    outputSource: isolate/quast_report
