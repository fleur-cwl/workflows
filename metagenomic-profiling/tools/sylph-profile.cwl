cwlVersion: v1.2
class: CommandLineTool
label: Estimate which genomes are in a sample, and how much of each (sylph)
baseCommand: [sylph, profile]
requirements:
  InlineJavascriptRequirement: {}
hints:
  DockerRequirement:
    dockerPull: quay.io/biocontainers/sylph:1.0.0--hb42e459_0
  ResourceRequirement:
    coresMin: 4
    ramMin: 2000
inputs:
  id:
    type: string
    doc: Sample name, used to name the output file.
  database:
    type: File
    inputBinding: {prefix: --databases}
  r1: File
  r2:
    type: File?
    doc: Leave out for single-end reads.
arguments:
  - valueFrom: |
      ${
        return inputs.r2
          ? ["--first-pairs", inputs.r1.path, "--second-pairs", inputs.r2.path]
          : ["--reads", inputs.r1.path];
      }
  - {prefix: --output-file, valueFrom: $(inputs.id).sylph.tsv}
  - {prefix: -t, valueFrom: $(runtime.cores)}
outputs:
  profile:
    type: File
    outputBinding: {glob: $(inputs.id).sylph.tsv}
