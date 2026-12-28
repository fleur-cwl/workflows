cwlVersion: v1.2
class: CommandLineTool
label: Combine an isolate's assembly and results into tables
doc: What was skipped because the isolate failed a check is left out.
baseCommand: python3
hints:
  DockerRequirement:
    dockerPull: quay.io/biocontainers/python:3.12
  ResourceRequirement:
    coresMin: 1
    ramMin: 500
inputs:
  script:
    type: File
    default: {class: File, location: summarize_assembly.py}
    inputBinding: {position: 0}
  id:
    type: string
    inputBinding: {prefix: --id, position: 1}
  checks:
    type: File[]
    doc: The results of the quality checks, that of the reads first.
    inputBinding: {prefix: --checks, position: 1}
  assembly:
    type: File?
    doc: dragonflye's assembly.
    inputBinding: {prefix: --assembly, position: 1}
  quast:
    type: File?
    doc: QUAST's report.tsv.
    inputBinding: {prefix: --quast, position: 1}
  mlst:
    type: File?
    inputBinding: {prefix: --mlst, position: 1}
  mlst_log:
    type: File?
    inputBinding: {prefix: --mlst-log, position: 1}
  resistance:
    type: File?
    doc: abricate's results for resistance genes.
    inputBinding: {prefix: --resistance, position: 1}
  plasmids:
    type: File?
    doc: abricate's results for plasmid types.
    inputBinding: {prefix: --plasmids, position: 1}
outputs:
  summary:
    type: File
    outputBinding: {glob: summary.tsv}
  contigs:
    type: File
    outputBinding: {glob: contigs.tsv}
  genes:
    type: File
    outputBinding: {glob: genes.tsv}
