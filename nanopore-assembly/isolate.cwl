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
        reads: File
        r1: File?
        r2: File?
        reference: File?
        genome_size: int?
        mlst_scheme: string?
  high_quality: boolean
  medaka_model: string?
  resistance_database: string
  min_depth: float
  warn_depth: float
  warn_short_depth: float
  min_length: float
  max_length: float
  warn_contigs: int

steps:
  trim_long_reads:
    run: tools/fastplong.cwl
    in:
      reads: {source: sample, valueFrom: $(self.reads)}
    out: [trimmed, html_report, json_report]

  # Skipped if there are no Illumina reads
  trim_short_reads:
    run: https://raw.githubusercontent.com/common-workflow-library/bio-cwl-tools/810495363e06f80529633389ec25f8bb6b961844/fastp/fastp.cwl
    when: $(inputs.fastq1 !== null)
    in:
      fastq1: {source: sample, valueFrom: $(self.r1)}
      fastq2: {source: sample, valueFrom: $(self.r2)}
      threads: {default: 2}
    out: [out_fastq1, out_fastq2, html_report, json_report]

  # An isolate that fails a check skips the steps after it. A skipped check has
  # no answer (null), so the steps ask for true.
  check_reads:
    run: ../bacterial-typing/tools/check-reads.cwl
    in:
      report: trim_long_reads/json_report
      short_report: trim_short_reads/json_report
      genome_size: {source: sample, valueFrom: $(self.genome_size)}
      min_depth: min_depth
      warn_depth: warn_depth
      warn_short_depth: warn_short_depth
    out: [ok, check]

  assemble:
    run: tools/dragonflye.cwl
    when: $(inputs.ok === true)
    in:
      ok: check_reads/ok
      genome_size: {source: sample, valueFrom: $(self.genome_size)}
      # Without the size, dragonflye guesses it. If that is too small, it leaves
      # out reads that seem to be too many. So use them all (0)
      depth: {source: sample, valueFrom: "$(self.genome_size ? null : 0)"}
      reads: trim_long_reads/trimmed
      r1: trim_short_reads/out_fastq1
      r2: trim_short_reads/out_fastq2
      high_quality: high_quality
      medaka_model: medaka_model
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
    when: $(inputs.ok === true)
    in:
      ok: check_reads/ok
      srcfile: quast/html
      newname: {source: sample, valueFrom: $(self.id).quast.html}
    out: [outfile]

  quast:
    run: ../bacterial-typing/tools/quast.cwl
    when: $(inputs.ok === true)
    in:
      ok: check_reads/ok
      assembly: name_assembly/outfile
      reference: {source: sample, valueFrom: $(self.reference)}
    out: [tsv, html]

  check_assembly:
    run: ../bacterial-typing/tools/check-assembly.cwl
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
    run: ../bacterial-typing/tools/mlst.cwl
    when: $(inputs.ok === true)
    in:
      ok: check_assembly/ok
      assembly: name_assembly/outfile
      scheme: {source: sample, valueFrom: $(self.mlst_scheme)}
    out: [tsv, log]

  find_resistance_genes:
    run: ../bacterial-typing/tools/abricate.cwl
    when: $(inputs.ok === true)
    in:
      ok: check_assembly/ok
      assembly: name_assembly/outfile
      database: resistance_database
    out: [tsv]

  find_plasmids:
    run: ../bacterial-typing/tools/abricate.cwl
    when: $(inputs.ok === true)
    in:
      ok: check_assembly/ok
      assembly: name_assembly/outfile
      database: {default: plasmidfinder}
    out: [tsv]

  summarize:
    run: tools/summarize-assembly.cwl
    in:
      id: {source: sample, valueFrom: $(self.id)}
      checks: {source: [check_reads/check, check_assembly/check], pickValue: all_non_null}
      assembly: name_assembly/outfile
      quast: quast/tsv
      mlst: mlst/tsv
      mlst_log: mlst/log
      resistance: find_resistance_genes/tsv
      plasmids: find_plasmids/tsv
    out: [summary, contigs, genes]

outputs:
  summary: {type: File, outputSource: summarize/summary}
  contigs: {type: File, outputSource: summarize/contigs}
  genes: {type: File, outputSource: summarize/genes}
  assembly: {type: File?, outputSource: name_assembly/outfile}
  graph: {type: File?, outputSource: name_graph/outfile}
  fastplong_report: {type: File, outputSource: name_fastplong_report/outfile}
  fastp_report: {type: File?, outputSource: name_fastp_report/outfile}
  quast_report: {type: File?, outputSource: name_quast_report/outfile}
