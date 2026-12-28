cwlVersion: v1.2
class: Workflow
label: Assemble and type one isolate

requirements:
  StepInputExpressionRequirement: {}
  MultipleInputFeatureRequirement: {}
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
        genome_size: int?
        mlst_scheme: string?
  resistance_database: string
  min_depth: float
  warn_depth: float
  min_length: float
  max_length: float
  warn_contigs: int

steps:
  trim:
    run: https://raw.githubusercontent.com/common-workflow-library/bio-cwl-tools/810495363e06f80529633389ec25f8bb6b961844/fastp/fastp.cwl
    in:
      fastq1: {source: sample, valueFrom: $(self.r1)}
      fastq2: {source: sample, valueFrom: $(self.r2)}
      threads: {default: 2}
    out: [out_fastq1, out_fastq2, html_report, json_report]

  # An isolate that fails a check skips the steps after it. A skipped check has
  # no answer (null), so the steps ask for true.
  check_reads:
    run: tools/check-reads.cwl
    in:
      report: trim/json_report
      genome_size: {source: sample, valueFrom: $(self.genome_size)}
      min_depth: min_depth
      warn_depth: warn_depth
    out: [ok, check]

  assemble:
    run: tools/shovill.cwl
    when: $(inputs.ok === true)
    in:
      ok: check_reads/ok
      genome_size: {source: sample, valueFrom: $(self.genome_size)}
      # Without the size, shovill guesses it, often too small, and leaves out reads
      # that seem to be too many. So use them all (0)
      depth: {source: sample, valueFrom: "$(self.genome_size ? null : 0)"}
      r1: trim/out_fastq1
      r2: trim/out_fastq2
    out: [contigs, graph]

  # The tools always give their files the same names, so name them by sample
  name_assembly:
    run: https://raw.githubusercontent.com/common-workflow-library/bio-cwl-tools/810495363e06f80529633389ec25f8bb6b961844/util/rename.cwl
    when: $(inputs.ok === true)
    in:
      ok: check_reads/ok
      srcfile: assemble/contigs
      newname: {source: sample, valueFrom: $(self.id).fasta}
    out: [outfile]

  name_graph:
    run: https://raw.githubusercontent.com/common-workflow-library/bio-cwl-tools/810495363e06f80529633389ec25f8bb6b961844/util/rename.cwl
    when: $(inputs.ok === true)
    in:
      ok: check_reads/ok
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
    when: $(inputs.ok === true)
    in:
      ok: check_reads/ok
      srcfile: quast/html
      newname: {source: sample, valueFrom: $(self.id).quast.html}
    out: [outfile]

  quast:
    run: tools/quast.cwl
    when: $(inputs.ok === true)
    in:
      ok: check_reads/ok
      assembly: name_assembly/outfile
      reference: {source: sample, valueFrom: $(self.reference)}
    out: [tsv, html]

  check_assembly:
    run: tools/check-assembly.cwl
    when: $(inputs.reads_ok === true)
    in:
      reads_ok: check_reads/ok
      quast: quast/tsv
      genome_size: {source: sample, valueFrom: $(self.genome_size)}
      min_length: min_length
      max_length: max_length
      warn_contigs: warn_contigs
    out: [ok, check]

  mlst:
    run: tools/mlst.cwl
    when: $(inputs.ok === true)
    in:
      ok: check_assembly/ok
      assembly: name_assembly/outfile
      scheme: {source: sample, valueFrom: $(self.mlst_scheme)}
    out: [tsv, log]

  find_resistance_genes:
    run: tools/abricate.cwl
    when: $(inputs.ok === true)
    in:
      ok: check_assembly/ok
      assembly: name_assembly/outfile
      database: resistance_database
    out: [tsv]

  find_plasmids:
    run: tools/abricate.cwl
    when: $(inputs.ok === true)
    in:
      ok: check_assembly/ok
      assembly: name_assembly/outfile
      database: {default: plasmidfinder}
    out: [tsv]

  summarize:
    run: tools/summarize-isolate.cwl
    in:
      id: {source: sample, valueFrom: $(self.id)}
      checks: {source: [check_reads/check, check_assembly/check], pickValue: all_non_null}
      quast: quast/tsv
      mlst: mlst/tsv
      mlst_log: mlst/log
      resistance: find_resistance_genes/tsv
      plasmids: find_plasmids/tsv
    out: [summary, genes]

outputs:
  summary: {type: File, outputSource: summarize/summary}
  genes: {type: File, outputSource: summarize/genes}
  assembly: {type: File?, outputSource: name_assembly/outfile}
  graph: {type: File?, outputSource: name_graph/outfile}
  fastp_report: {type: File, outputSource: name_fastp_report/outfile}
  quast_report: {type: File?, outputSource: name_quast_report/outfile}
