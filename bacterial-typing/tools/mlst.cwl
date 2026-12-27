cwlVersion: v1.2
class: CommandLineTool
label: Sequence type of an assembly (mlst)
baseCommand: [mlst, --quiet, --full, --nopath]
hints:
  DockerRequirement:
    dockerPull: quay.io/biocontainers/mlst:2.35.0--hdfd78af_1
  ResourceRequirement:
    coresMin: 1
    ramMin: 1000
inputs:
  assembly:
    type: File
    inputBinding: {position: 1}
  scheme:
    type: string?
    doc: |
      Such as klebsiella; `mlst --longlist` lists them. Detected if left out.
      When schemes tie, mlst picks one at random and says so in the log.
    inputBinding: {prefix: --scheme}
stdout: mlst.tsv
stderr: mlst.log
outputs:
  tsv:
    type: stdout
  log:
    type: stderr
