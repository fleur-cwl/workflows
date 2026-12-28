cwlVersion: v1.2
class: CommandLineTool
label: Combine a sample's results into tables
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
    default: {class: File, location: summarize_sample.py}
    inputBinding: {position: 0}
  id:
    type: string
    inputBinding: {prefix: --id, position: 1}
  fastp:
    type: File
    doc: fastp's JSON report.
    inputBinding: {prefix: --fastp, position: 1}
  amplicons:
    type: File?
    inputBinding: {prefix: --amplicons, position: 1}
  coverage:
    type: File?
    inputBinding: {prefix: --coverage, position: 1}
  mask:
    type: File?
    inputBinding: {prefix: --mask, position: 1}
  vcf:
    type: File?
    inputBinding: {prefix: --vcf, position: 1}
  min_depth:
    type: int
    inputBinding: {prefix: --min-depth, position: 1}
  min_covered:
    type: float
    inputBinding: {prefix: --min-covered, position: 1}
  warn_covered:
    type: float
    inputBinding: {prefix: --warn-covered, position: 1}
outputs:
  summary:
    type: File
    outputBinding: {glob: summary.tsv}
  variants:
    type: File
    outputBinding: {glob: variants.tsv}
  amplicons:
    type: File
    outputBinding: {glob: amplicons.tsv}
