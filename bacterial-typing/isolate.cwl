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
        r1: File
        r2: File
        reference: File?
        mlst_scheme: string?
  resistance_database: string

steps:
  trim:
    run: https://raw.githubusercontent.com/common-workflow-library/bio-cwl-tools/810495363e06f80529633389ec25f8bb6b961844/fastp/fastp.cwl
    in:
      fastq1: {source: sample, valueFrom: $(self.r1)}
      fastq2: {source: sample, valueFrom: $(self.r2)}
      threads: {default: 2}
    out: [out_fastq1, out_fastq2, html_report]

  assemble:
    run: tools/shovill.cwl
    in:
      r1: trim/out_fastq1
      r2: trim/out_fastq2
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

  name_fastp_report:
    run: https://raw.githubusercontent.com/common-workflow-library/bio-cwl-tools/810495363e06f80529633389ec25f8bb6b961844/util/rename.cwl
    in:
      srcfile: trim/html_report
      newname: {source: sample, valueFrom: $(self.id).fastp.html}
    out: [outfile]

  name_quast_report:
    run: https://raw.githubusercontent.com/common-workflow-library/bio-cwl-tools/810495363e06f80529633389ec25f8bb6b961844/util/rename.cwl
    in:
      srcfile: quast/html
      newname: {source: sample, valueFrom: $(self.id).quast.html}
    out: [outfile]

  quast:
    run: tools/quast.cwl
    in:
      assembly: name_assembly/outfile
      reference: {source: sample, valueFrom: $(self.reference)}
    out: [tsv, html]

  mlst:
    run: tools/mlst.cwl
    in:
      assembly: name_assembly/outfile
      scheme: {source: sample, valueFrom: $(self.mlst_scheme)}
    out: [tsv, log]

  find_resistance_genes:
    run: tools/abricate.cwl
    in:
      assembly: name_assembly/outfile
      database: resistance_database
    out: [tsv]

  find_plasmids:
    run: tools/abricate.cwl
    in:
      assembly: name_assembly/outfile
      database: {default: plasmidfinder}
    out: [tsv]

outputs:
  assembly: {type: File, outputSource: name_assembly/outfile}
  graph: {type: File, outputSource: name_graph/outfile}
  fastp_report: {type: File, outputSource: name_fastp_report/outfile}
  quast_report: {type: File, outputSource: name_quast_report/outfile}
  quast: {type: File, outputSource: quast/tsv}
  mlst: {type: File, outputSource: mlst/tsv}
  mlst_log: {type: File, outputSource: mlst/log}
  resistance: {type: File, outputSource: find_resistance_genes/tsv}
  plasmids: {type: File, outputSource: find_plasmids/tsv}
