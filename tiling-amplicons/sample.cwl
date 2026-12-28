cwlVersion: v1.2
class: Workflow
label: Consensus genome of one sample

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
  primer_bed: File
  reference:
    type: File
    secondaryFiles: [.bwt.2bit.64, .ann, .amb, .pac, ".0123"]
  depth: int
  min_mapping_quality: int
  primer_distance: int
  min_depth: int
  min_frequency: float
  fixed_frequency: float
  min_strand_frequency: float
  min_covered: float
  warn_covered: float

steps:
  trim:
    run: https://raw.githubusercontent.com/common-workflow-library/bio-cwl-tools/810495363e06f80529633389ec25f8bb6b961844/fastp/fastp.cwl
    in:
      fastq1: {source: sample, valueFrom: $(self.r1)}
      fastq2: {source: sample, valueFrom: $(self.r2)}
      # More threads would write the reads in another order each time, and clip_primers
      # would then keep slightly different ones
      threads: {default: 1}
      # fastp's own defaults, as in amplicon-nf. fastp.cwl's are stricter, and
      # lose reads that a poorly amplified sample needs
      qualified_phred_quality: {default: 15}
      unqualified_phred_quality: {default: 40}
      min_length_required: {default: 15}
    out: [out_fastq1, out_fastq2, html_report, json_report]

  map:
    run: tools/map-reads.cwl
    in:
      genome: reference
      r1: trim/out_fastq1
      r2: trim/out_fastq2
    out: [mapped_reads]

  clip_primers:
    run: tools/clip-primers.cwl
    in:
      mapped_reads: map/mapped_reads
      primer_bed: primer_bed
      depth: depth
      min_mapping_quality: min_mapping_quality
      primer_distance: primer_distance
      name: {source: sample, valueFrom: $(self.id)}
    out: [clipped_reads, amplicons, coverage]

  # From here on, samples without reads of the virus are skipped
  find_variants:
    run: tools/freebayes.cwl
    when: $(inputs.reads !== null)
    in:
      reads: clip_primers/clipped_reads
      reference: reference
      min_frequency: min_frequency
      min_depth: min_depth
    out: [gvcf]

  select_variants:
    run: tools/select-variants.cwl
    when: $(inputs.gvcf !== null)
    in:
      gvcf: find_variants/gvcf
      primer_bed: primer_bed
      min_depth: min_depth
      min_frequency: min_frequency
      fixed_frequency: fixed_frequency
      min_strand_frequency: min_strand_frequency
    out: [variants, mask]

  make_consensus:
    run: tools/make-consensus.cwl
    when: $(inputs.variants !== null)
    in:
      reference: reference
      variants: select_variants/variants
      mask: select_variants/mask
      name: {source: sample, valueFrom: $(self.id)}
    out: [consensus, vcf]

  name_fastp_report:
    run: https://raw.githubusercontent.com/common-workflow-library/bio-cwl-tools/810495363e06f80529633389ec25f8bb6b961844/util/rename.cwl
    in:
      srcfile: trim/html_report
      newname: {source: sample, valueFrom: $(self.id).fastp.html}
    out: [outfile]

  summarize:
    run: tools/summarize-sample.cwl
    in:
      id: {source: sample, valueFrom: $(self.id)}
      fastp: trim/json_report
      amplicons: clip_primers/amplicons
      coverage: clip_primers/coverage
      mask: select_variants/mask
      vcf: make_consensus/vcf
      min_depth: min_depth
      min_covered: min_covered
      warn_covered: warn_covered
    out: [summary, variants, amplicons]

outputs:
  summary: {type: File, outputSource: summarize/summary}
  variants: {type: File, outputSource: summarize/variants}
  amplicons: {type: File, outputSource: summarize/amplicons}
  consensus: {type: File?, outputSource: make_consensus/consensus}
  vcf: {type: File?, outputSource: make_consensus/vcf}
  mapped_reads: {type: File?, secondaryFiles: [.bai], outputSource: clip_primers/clipped_reads}
  fastp_report: {type: File, outputSource: name_fastp_report/outfile}
