cwlVersion: v1.2
class: CommandLineTool
label: Assemble a bacterial isolate from Nanopore reads (dragonflye)
doc: |
  Drops short reads, subsamples the rest to a sensible depth, assembles them
  with Flye, polishes the contigs (Racon; Medaka if given a model; Polypolish if
  given short reads), and makes circular ones start at a standard gene.
baseCommand: dragonflye
requirements:
  InlineJavascriptRequirement: {}
  # Medaka downloads the model
  NetworkAccess:
    networkAccess: $(inputs.medaka_model !== null)
hints:
  DockerRequirement:
    dockerPull: quay.io/biocontainers/dragonflye:1.2.1--hdfd78af_0
  ResourceRequirement:
    coresMin: 8
    ramMin: 16384
inputs:
  reads:
    type: File
    inputBinding: {prefix: --reads}
  r1:
    type: File?
    doc: Illumina reads of the same isolate, to polish the assembly with.
    inputBinding: {prefix: --R1}
  r2:
    type: File?
    inputBinding: {prefix: --R2}
  high_quality:
    type: boolean?
    doc: For reads with less than 5% errors, from recent chemistry and basecalling.
    inputBinding: {prefix: --nanohq}
  medaka_model:
    type: string?
    doc: |
      Polish with Medaka too. The model must match the flow cell and basecaller,
      such as r1041_e82_400bps_sup_v4.3.0; `medaka tools list_models` lists them.
    inputBinding: {prefix: --model}
  depth:
    type: int?
    doc: Subsample the reads to this depth. 0 = use them all; 150 if left out.
    inputBinding: {prefix: --depth}
  min_read_length:
    type: int?
    doc: Drop shorter reads; 1000 if left out.
    inputBinding: {prefix: --minreadlen}
  genome_size:
    type: string?
    doc: Such as 5M. Estimated from the reads if left out.
    inputBinding: {prefix: --gsize}
arguments:
  - {prefix: --outdir, valueFrom: dragonflye}
  - {prefix: --tmpdir, valueFrom: $(runtime.tmpdir)}
  - {prefix: --cpus, valueFrom: $(runtime.cores)}
  - {prefix: --ram, valueFrom: $(Math.floor(runtime.ram / 1024))}
outputs:
  contigs:
    type: File
    outputBinding:
      # The first is missing if no contig has a gene to start at
      glob: [dragonflye/contigs.reoriented.fa, dragonflye/contigs.fa]
      outputEval: $(self[0])
  graph:
    type: File
    doc: Flye's assembly graph, before polishing.
    outputBinding: {glob: dragonflye/flye-unpolished.gfa}
  log:
    type: File
    outputBinding: {glob: dragonflye/dragonflye.log}
