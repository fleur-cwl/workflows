cwlVersion: v1.2
class: Workflow
label: Resistance genes in finished genomes
doc: Runs AMRFinderPlus on each genome. make-answers.py makes the known answers of it.

$namespaces:
  fleur: https://github.com/fleur-cwl/fleur#

requirements:
  ScatterFeatureRequirement: {}

inputs:
  genomes:
    type: File[]
    doc: Genomes (FASTA, may be gzipped).

steps:
  amrfinder:
    scatter: genome
    fleur:tag: $(inputs.genome.nameroot)
    in: {genome: genomes}
    out: [tsv]
    run:
      class: CommandLineTool
      label: Find resistance genes (AMRFinderPlus)
      baseCommand: [amrfinder, --quiet, --print_node, --plus]
      requirements:
        InlineJavascriptRequirement: {}
      hints:
        # The version of the program, then of NCBI's database, which is in the image
        DockerRequirement:
          dockerPull: staphb/ncbi-amrfinderplus:4.2.7-2026-10-29.1
        ResourceRequirement:
          coresMin: 4
          ramMin: 4000
      arguments: [--threads, $(runtime.cores)]
      inputs:
        genome: {type: File, inputBinding: {prefix: --nucleotide}}
      stdout: $(inputs.genome.basename.split('.')[0]).tsv
      outputs:
        tsv: {type: stdout}

outputs:
  genes:
    type: File[]
    outputSource: amrfinder/tsv
