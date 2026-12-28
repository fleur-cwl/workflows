cwlVersion: v1.2
class: CommandLineTool
label: Put FASTA files into one
# Reads nothing if there are no files
baseCommand: [awk, "1"]
hints:
  DockerRequirement:
    dockerPull: quay.io/biocontainers/python:3.12
  ResourceRequirement:
    coresMin: 1
    ramMin: 500
inputs:
  genomes:
    type: File[]
    inputBinding: {position: 1}
arguments:
  - {valueFrom: /dev/null, position: 2}
stdout: genomes.fasta
outputs:
  combined:
    type: stdout
