cwlVersion: v1.2
class: CommandLineTool
label: Trim and filter long reads (fastplong)
doc: |
  Finds and trims adapters, splits reads that have one in the middle, and drops
  reads of low quality.
baseCommand: fastplong
hints:
  DockerRequirement:
    dockerPull: quay.io/biocontainers/fastplong:0.7.0--h43da1c4_0
  ResourceRequirement:
    coresMin: 4
    ramMin: 2048
inputs:
  reads:
    type: File
    inputBinding: {prefix: --in}
  qualified_quality:
    type: int?
    doc: Bases below this quality count as low quality; 15 if left out.
    inputBinding: {prefix: --qualified_quality_phred}
  low_quality_percent:
    type: int?
    doc: Drop reads with more low quality bases than this; 40 if left out.
    inputBinding: {prefix: --unqualified_percent_limit}
  min_length:
    type: int?
    doc: Drop shorter reads; 20 if left out.
    inputBinding: {prefix: --length_required}
arguments:
  - {prefix: --out, valueFrom: trimmed.fastq.gz}
  - {prefix: --thread, valueFrom: $(runtime.cores)}
outputs:
  trimmed:
    type: File
    outputBinding: {glob: trimmed.fastq.gz}
  html_report:
    type: File
    outputBinding: {glob: fastplong.html}
  json_report:
    type: File
    outputBinding: {glob: fastplong.json}
