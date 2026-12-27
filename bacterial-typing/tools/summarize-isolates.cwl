cwlVersion: v1.2
class: CommandLineTool
label: Combine the isolates' results into tables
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
    default: {class: File, location: summarize_isolates.py}
    inputBinding: {position: 0}
  ids:
    type: string[]
    inputBinding: {prefix: --ids, position: 1}
  quast:
    type: File[]
    doc: QUAST's report.tsv files, in the order of ids.
    inputBinding: {prefix: --quast, position: 1}
  mlst:
    type: File[]
    inputBinding: {prefix: --mlst, position: 1}
  mlst_logs:
    type: File[]
    inputBinding: {prefix: --mlst-logs, position: 1}
  resistance:
    type: File[]
    doc: abricate's results for resistance genes, in the order of ids.
    inputBinding: {prefix: --resistance, position: 1}
  plasmids:
    type: File[]
    doc: abricate's results for plasmid types, in the order of ids.
    inputBinding: {prefix: --plasmids, position: 1}
outputs:
  summary:
    type: File
    outputBinding: {glob: summary.tsv}
  genes:
    type: File
    outputBinding: {glob: genes.tsv}
