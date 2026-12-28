cwlVersion: v1.2
class: CommandLineTool
label: Is the assembly about as long as it should be?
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
  quast:
    type: File
    doc: QUAST's report.tsv.
    inputBinding: {prefix: --quast, position: 2}
  genome_size:
    type: int?
    doc: Expected size of the genome, in bases. The length isn't checked if left out.
    inputBinding: {prefix: --genome-size, position: 2}
  min_length:
    type: float
    doc: Shortest total length that passes, in % of the genome size.
    inputBinding: {prefix: --min-length, position: 2}
  max_length:
    type: float
    doc: Longest total length that passes, in % of the genome size.
    inputBinding: {prefix: --max-length, position: 2}
  warn_contigs:
    type: int
    doc: Warn of more contigs than this.
    inputBinding: {prefix: --warn-contigs, position: 2}
arguments:
  - {valueFrom: assembly, position: 1}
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
