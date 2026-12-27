cwlVersion: v1.2
class: Workflow
label: Assemble and type one isolate

requirements:
  StepInputExpressionRequirement: {}
  InlineJavascriptRequirement: {}

inputs:
  sample:
    type:
      type: record
      name: sample
      fields:
        id: string
        reads: File
        r1: File?
        r2: File?
        reference: File?
        mlst_scheme: string?
  high_quality: boolean
  medaka_model: string?
  resistance_database: string

steps:
  trim_long_reads:
    run: tools/fastplong.cwl
    in:
      reads: {source: sample, valueFrom: $(self.reads)}
    out: [trimmed, html_report]

  # Skipped if there are no Illumina reads
  trim_short_reads:
    run: https://raw.githubusercontent.com/common-workflow-library/bio-cwl-tools/810495363e06f80529633389ec25f8bb6b961844/fastp/fastp.cwl
    when: $(inputs.fastq1 !== null)
    in:
      fastq1: {source: sample, valueFrom: $(self.r1)}
      fastq2: {source: sample, valueFrom: $(self.r2)}
      threads: {default: 2}
    out: [out_fastq1, out_fastq2, html_report]

  assemble:
    run: tools/dragonflye.cwl
    in:
      reads: trim_long_reads/trimmed
      r1: trim_short_reads/out_fastq1
      r2: trim_short_reads/out_fastq2
      high_quality: high_quality
      medaka_model: medaka_model
    out: [contigs, graph]

  # The tools always give their files the same names, so name them by sample
  name_assembly:
    run: https://raw.githubusercontent.com/common-workflow-library/bio-cwl-tools/810495363e06f80529633389ec25f8bb6b961844/util/rename.cwl
    in:
      srcfile: assemble/contigs
      newname: {source: sample, valueFrom: $(self.id).fasta}
    out: [outfile]

  name_graph:
    run: https://raw.githubusercontent.com/common-workflow-library/bio-cwl-tools/810495363e06f80529633389ec25f8bb6b961844/util/rename.cwl
    in:
      srcfile: assemble/graph
      newname: {source: sample, valueFrom: $(self.id).gfa}
    out: [outfile]

  name_fastplong_report:
    run: https://raw.githubusercontent.com/common-workflow-library/bio-cwl-tools/810495363e06f80529633389ec25f8bb6b961844/util/rename.cwl
    in:
      srcfile: trim_long_reads/html_report
      newname: {source: sample, valueFrom: $(self.id).fastplong.html}
    out: [outfile]

  name_fastp_report:
    run: https://raw.githubusercontent.com/common-workflow-library/bio-cwl-tools/810495363e06f80529633389ec25f8bb6b961844/util/rename.cwl
    when: $(inputs.srcfile !== null)
    in:
      srcfile: trim_short_reads/html_report
      newname: {source: sample, valueFrom: $(self.id).fastp.html}
    out: [outfile]

  name_quast_report:
    run: https://raw.githubusercontent.com/common-workflow-library/bio-cwl-tools/810495363e06f80529633389ec25f8bb6b961844/util/rename.cwl
    in:
      srcfile: quast/html
      newname: {source: sample, valueFrom: $(self.id).quast.html}
    out: [outfile]

  quast:
    run: ../bacterial-typing/tools/quast.cwl
    in:
      assembly: name_assembly/outfile
      reference: {source: sample, valueFrom: $(self.reference)}
    out: [tsv, html]

  mlst:
    run: ../bacterial-typing/tools/mlst.cwl
    in:
      assembly: name_assembly/outfile
      scheme: {source: sample, valueFrom: $(self.mlst_scheme)}
    out: [tsv, log]

  find_resistance_genes:
    run: ../bacterial-typing/tools/abricate.cwl
    in:
      assembly: name_assembly/outfile
      database: resistance_database
    out: [tsv]

  find_plasmids:
    run: ../bacterial-typing/tools/abricate.cwl
    in:
      assembly: name_assembly/outfile
      database: {default: plasmidfinder}
    out: [tsv]

outputs:
  assembly: {type: File, outputSource: name_assembly/outfile}
  graph: {type: File, outputSource: name_graph/outfile}
  fastplong_report: {type: File, outputSource: name_fastplong_report/outfile}
  fastp_report: {type: File?, outputSource: name_fastp_report/outfile}
  quast_report: {type: File, outputSource: name_quast_report/outfile}
  quast: {type: File, outputSource: quast/tsv}
  mlst: {type: File, outputSource: mlst/tsv}
  mlst_log: {type: File, outputSource: mlst/log}
  resistance: {type: File, outputSource: find_resistance_genes/tsv}
  plasmids: {type: File, outputSource: find_plasmids/tsv}
