cwlVersion: v1.2
class: CommandLineTool
label: Assemble a bacterial isolate (shovill)
doc: |
  Subsamples the reads to a sensible depth, corrects them, assembles them with
  SPAdes, corrects the contigs, and drops short and thinly covered ones.
baseCommand: shovill
requirements:
  InlineJavascriptRequirement: {}
hints:
  DockerRequirement:
    dockerPull: quay.io/biocontainers/shovill:1.4.2--hdfd78af_1
  ResourceRequirement:
    coresMin: 4
    ramMin: 8192
inputs:
  r1:
    type: File
    inputBinding: {prefix: --R1}
  r2:
    type: File
    inputBinding: {prefix: --R2}
  depth:
    type: int?
    doc: Subsample the reads to this depth. 0 = use them all; 150 if left out.
    inputBinding: {prefix: --depth}
  genome_size:
    type: int?
    doc: |
      In bases. Estimated from the reads if left out: with fewer than about 15x,
      or many copies of small plasmids, much too small, and then shovill leaves
      out reads that it needs.
    inputBinding: {prefix: --gsize}
arguments:
  - {prefix: --outdir, valueFrom: shovill}
  - {prefix: --tmpdir, valueFrom: $(runtime.tmpdir)}
  - {prefix: --cpus, valueFrom: $(runtime.cores)}
  - {prefix: --ram, valueFrom: $(Math.floor(runtime.ram / 1024))}
outputs:
  contigs:
    type: File
    outputBinding: {glob: shovill/contigs.fa}
  graph:
    type: File
    outputBinding: {glob: shovill/spades.gfa}
  log:
    type: File
    outputBinding: {glob: shovill/shovill.log}
