cwlVersion: v1.2
class: CommandLineTool
label: Combine the samples' results into tables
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
    default: {class: File, location: summarize_profiles.py}
    inputBinding: {position: 0}
  ids:
    type: string[]
    inputBinding: {prefix: --ids, position: 1}
  profiles:
    type: File[]
    doc: sylph profiles, in the order of ids.
    inputBinding: {prefix: --profiles, position: 1}
  fastp_reports:
    type: File[]
    doc: fastp JSON reports, in the order of ids.
    inputBinding: {prefix: --fastp, position: 1}
outputs:
  profiles_table:
    type: File
    outputBinding: {glob: profiles.tsv}
  abundance_table:
    type: File
    outputBinding: {glob: abundance.tsv}
  reads_table:
    type: File
    outputBinding: {glob: reads.tsv}
