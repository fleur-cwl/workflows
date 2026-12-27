cwlVersion: v1.2
class: CommandLineTool
label: Search an assembly for the genes in a database (abricate)
baseCommand: [abricate, --quiet, --nopath]
hints:
  DockerRequirement:
    dockerPull: quay.io/biocontainers/abricate:1.4.0--h05cac1d_0
  ResourceRequirement:
    coresMin: 1
    ramMin: 1000
inputs:
  assembly:
    type: File
    inputBinding: {position: 1}
  database:
    type: string
    doc: One that comes with abricate, such as ncbi, resfinder, card, vfdb or plasmidfinder.
    inputBinding: {prefix: --db}
  min_identity:
    type: float?
    doc: Lowest DNA identity (%) to report; 80 if left out.
    inputBinding: {prefix: --minid}
  min_coverage:
    type: float?
    doc: Lowest share (%) of the gene to report; 80 if left out.
    inputBinding: {prefix: --mincov}
stdout: abricate.tsv
outputs:
  tsv:
    type: stdout
