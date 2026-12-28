cwlVersion: v1.2
class: CommandLineTool
label: Clip primers off mapped reads (align_trim)
doc: |
  Finds out which amplicon each read pair is from, clips the primers off, and
  leaves out reads of amplicons that have more than enough.
baseCommand: python3
hints:
  DockerRequirement:
    dockerPull: quay.io/biocontainers/align_trim:2.0.0--pyhdfd78af_0
  ResourceRequirement:
    coresMin: 1
    ramMin: 2048
inputs:
  script:
    type: File
    default: {class: File, location: clip_primers.py}
    inputBinding: {position: 0}
  mapped_reads:
    type: File
    doc: Sorted BAM file.
    inputBinding: {position: 1}
  primer_bed:
    type: File
    inputBinding: {position: 2}
  depth:
    type: int
    doc: Read pairs to keep of each amplicon; 0 = all.
    default: 200
    inputBinding: {position: 3}
  min_mapping_quality:
    type: int
    default: 20
    inputBinding: {position: 4}
  primer_distance:
    type: int
    doc: How many bases from a primer's end a read may start and still be of that primer.
    default: 35
    inputBinding: {position: 5}
  name:
    type: string
    doc: Name of the sample, for the BAM file.
    inputBinding: {position: 6}
outputs:
  clipped_reads:
    type: File?
    doc: Missing if there are no reads of the virus.
    secondaryFiles: [.bai]
    outputBinding: {glob: $(inputs.name).bam}
  amplicons:
    type: File?
    doc: Read pairs of each amplicon.
    outputBinding: {glob: clip.amplicons.tsv}
  coverage:
    type: File?
    doc: Depth of each position, before any reads were left out.
    outputBinding: {glob: clip.pre-normalisation.coverage.tsv}
