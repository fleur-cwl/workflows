cwlVersion: v1.2
class: CommandLineTool
label: Make a sylph database from genomes
baseCommand: [sylph, sketch]
hints:
  DockerRequirement:
    dockerPull: quay.io/biocontainers/sylph:1.0.0--hb42e459_0
  ResourceRequirement:
    coresMin: 4
    ramMin: 2000
inputs:
  genomes:
    type: File[]
    doc: One FASTA file per genome, optionally gzipped.
    inputBinding: {prefix: --genomes, position: 1}
arguments:
  - {prefix: --out-name-db, valueFrom: genomes}
  - {prefix: -t, valueFrom: $(runtime.cores)}
outputs:
  database:
    type: File
    outputBinding: {glob: genomes.syldb}
