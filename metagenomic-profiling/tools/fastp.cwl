cwlVersion: v1.2
class: CommandLineTool
label: Trim adapters and drop low-quality reads (fastp)
baseCommand: fastp
requirements:
  InlineJavascriptRequirement: {}
hints:
  DockerRequirement:
    dockerPull: quay.io/biocontainers/fastp:1.3.6--h43da1c4_0
  ResourceRequirement:
    coresMin: 4
    ramMin: 2000
inputs:
  id:
    type: string
    doc: Sample name, used to name the output files.
  r1:
    type: File
    inputBinding: {prefix: --in1}
  r2:
    type: File?
    doc: Leave out for single-end reads.
    inputBinding: {prefix: --in2}
arguments:
  - {prefix: --out1, valueFrom: $(inputs.id)_R1.trimmed.fastq.gz}
  - prefix: --out2
    valueFrom: |
      ${ return inputs.r2 ? inputs.id + "_R2.trimmed.fastq.gz" : null; }
  - {prefix: --json, valueFrom: $(inputs.id).fastp.json}
  - {prefix: --html, valueFrom: $(inputs.id).fastp.html}
  - {prefix: --thread, valueFrom: $(runtime.cores)}
outputs:
  trimmed_r1:
    type: File
    outputBinding: {glob: $(inputs.id)_R1.trimmed.fastq.gz}
  trimmed_r2:
    type: File?
    outputBinding: {glob: $(inputs.id)_R2.trimmed.fastq.gz}
  json:
    type: File
    outputBinding: {glob: $(inputs.id).fastp.json}
  html:
    type: File
    outputBinding: {glob: $(inputs.id).fastp.html}
