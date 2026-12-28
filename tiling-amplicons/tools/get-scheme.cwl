cwlVersion: v1.2
class: CommandLineTool
label: Get a primer scheme and its reference genome
baseCommand: python3
requirements:
  InlineJavascriptRequirement: {}
  NetworkAccess:
    networkAccess: $(inputs.scheme !== null)
hints:
  DockerRequirement:
    dockerPull: quay.io/biocontainers/python:3.12
  ResourceRequirement:
    coresMin: 1
    ramMin: 500
inputs:
  script:
    type: File
    default: {class: File, location: get_scheme.py}
    inputBinding: {position: 0}
  scheme:
    type: string?
    doc: Name of a scheme of https://github.com/quick-lab/primerschemes, such as artic-sars-cov-2/400/v4.0.0.
    inputBinding: {prefix: --scheme, position: 1}
  primers:
    type: File?
    doc: Instead of a name, a BED file of primers in that repository's format.
    inputBinding: {prefix: --primers, position: 1}
  reference:
    type: File?
    doc: The genome that the primers are on (FASTA).
    inputBinding: {prefix: --reference, position: 1}
outputs:
  primer_bed:
    type: File
    outputBinding: {glob: primer.bed}
  reference_fasta:
    type: File
    format: http://edamontology.org/format_1929
    outputBinding: {glob: reference.fasta}
