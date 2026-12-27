cwlVersion: v1.2
class: Workflow
label: Metagenomic profiling
doc: |
  Which organisms are in each metagenomic sample, and how much of each?
  Reads are trimmed with fastp and profiled with sylph, against a sylph database
  or against one made from the genomes given.

$namespaces:
  fleur: https://github.com/fleur-cwl/fleur#

requirements:
  ScatterFeatureRequirement: {}
  StepInputExpressionRequirement: {}
  InlineJavascriptRequirement: {}
  MultipleInputFeatureRequirement: {}

inputs:
  samples:
    doc: The samples' short reads, single- or paired-end.
    type:
      type: array
      items:
        type: record
        name: sample
        fields:
          id: {type: string, doc: Unique sample name.}
          r1: {type: File, doc: FASTQ file (of the first reads of each pair).}
          r2: {type: File?, doc: FASTQ file of the second reads of each pair.}
  genomes:
    type: File[]?
    doc: Genomes to look for, one FASTA file each. Give either these or a database.
  database:
    type: File?
    doc: A sylph database (.syldb) to look in, instead of genomes.

steps:
  sketch_genomes:
    run: tools/sylph-sketch.cwl
    when: $(inputs.genomes !== null)
    in: {genomes: genomes}
    out: [database]

  trim:
    run: tools/fastp.cwl
    scatter: sample
    fleur:tag: $(inputs.sample.id)
    in:
      sample: samples
      id: {valueFrom: $(inputs.sample.id)}
      r1: {valueFrom: $(inputs.sample.r1)}
      r2: {valueFrom: $(inputs.sample.r2)}
    out: [trimmed_r1, trimmed_r2, json, html]

  profile:
    run: tools/sylph-profile.cwl
    scatter: [sample, r1, r2]
    scatterMethod: dotproduct
    fleur:tag: $(inputs.sample.id)
    in:
      sample: samples
      id: {valueFrom: $(inputs.sample.id)}
      r1: trim/trimmed_r1
      r2: trim/trimmed_r2
      database:
        source: [sketch_genomes/database, database]
        pickValue: the_only_non_null
    out: [profile]

  summarize:
    run: tools/summarize-profiles.cwl
    in:
      samples: samples
      ids: {valueFrom: "$(inputs.samples.map(function (s) { return s.id; }))"}
      profiles: profile/profile
      fastp_reports: trim/json
    out: [profiles_table, abundance_table, reads_table]

outputs:
  abundance_table:
    type: File
    doc: Sequence abundance (%) of every genome found, by sample.
    outputSource: summarize/abundance_table
  profiles_table:
    type: File
    doc: One row per sample and genome found, with ANI and coverage.
    outputSource: summarize/profiles_table
  reads_table:
    type: File
    doc: Reads before and after trimming.
    outputSource: summarize/reads_table
  sylph_profiles:
    type: File[]
    doc: sylph's own output, by sample.
    outputSource: profile/profile
  fastp_reports:
    type: File[]
    doc: fastp's HTML reports.
    outputSource: trim/html
