cwlVersion: v1.2
class: CommandLineTool
label: Are there enough reads after trimming?
baseCommand: python3
requirements:
  InlineJavascriptRequirement: {}
hints:
  DockerRequirement:
    dockerPull: quay.io/biocontainers/python:3.12
  ResourceRequirement:
    coresMin: 1
    ramMin: 500
inputs:
  script:
    type: File
    default: {class: File, location: check_quality.py}
    inputBinding: {position: 0}
  fastp:
    type: File
    doc: fastp's JSON report.
    inputBinding: {prefix: --fastp, position: 2}
  genome_size:
    type: int
    doc: Expected size of the genome, in bases.
    inputBinding: {prefix: --genome-size, position: 2}
  min_depth:
    type: float
    inputBinding: {prefix: --min-depth, position: 2}
  warn_depth:
    type: float
    inputBinding: {prefix: --warn-depth, position: 2}
arguments:
  - {valueFrom: reads, position: 1}
outputs:
  ok:
    type: boolean
    doc: Whether to go on with the sample.
    outputBinding:
      glob: check.json
      loadContents: true
      outputEval: $(JSON.parse(self[0].contents).ok)
  check:
    type: File
    outputBinding: {glob: check.json}
