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
    default: {class: File, location: summarize_assemblies.py}
    inputBinding: {position: 0}
  ids:
    type: string[]
    inputBinding: {prefix: --ids, position: 1}
  assemblies:
    type: File[]
    doc: dragonflye's assemblies, in the order of ids, as are the rest.
    inputBinding: {prefix: --assemblies, position: 1}
  quast:
    type: File[]
    doc: QUAST's report.tsv files.
    inputBinding: {prefix: --quast, position: 1}
  mlst:
    type: File[]
    inputBinding: {prefix: --mlst, position: 1}
  mlst_logs:
    type: File[]
    inputBinding: {prefix: --mlst-logs, position: 1}
  resistance:
    type: File[]
    doc: abricate's results for resistance genes.
    inputBinding: {prefix: --resistance, position: 1}
  plasmids:
    type: File[]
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
