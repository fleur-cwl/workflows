cwlVersion: v1.2
class: CommandLineTool
label: Assembly statistics (QUAST)
baseCommand: quast.py
hints:
  DockerRequirement:
    dockerPull: quay.io/biocontainers/quast:5.2.0--py39pl5321heaaa4ec_4
  ResourceRequirement:
    coresMin: 2
    ramMin: 2000
inputs:
  assembly:
    type: File
    inputBinding: {position: 1}
  reference:
    type: File?
    doc: A finished genome of the same strain or a close one, to compare with.
    inputBinding: {prefix: -r}
arguments:
  - {prefix: --threads, valueFrom: $(runtime.cores)}
  - {prefix: --output-dir, valueFrom: quast}
  - --no-icarus
  - --no-plots
outputs:
  tsv:
    type: File
    outputBinding: {glob: quast/report.tsv}
  html:
    type: File
    outputBinding: {glob: quast/report.html}
