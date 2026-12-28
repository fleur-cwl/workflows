cwlVersion: v1.2
class: CommandLineTool
label: Put tables with the same columns into one
baseCommand: [awk, 'FNR > 1 || NR == 1']
hints:
  DockerRequirement:
    dockerPull: quay.io/biocontainers/python:3.12
  ResourceRequirement:
    coresMin: 1
    ramMin: 500
inputs:
  tables:
    type: File[]
    inputBinding: {position: 1}
  name:
    type: string
    doc: Name of the table to write.
stdout: $(inputs.name)
outputs:
  table:
    type: stdout
