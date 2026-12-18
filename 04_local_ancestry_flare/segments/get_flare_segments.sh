#!/bin/bash
# Convert a FLARE .anc.vcf.gz file into ancestry segments and per-sample ancestry summaries.
# Author: wgonzalezrivera
#
# Usage: ./get_flare_segments.sh <flare_output.anc.vcf.gz> <output_prefix>
#
# Outputs:
#   <output_prefix>_msp.tsv               per-site ancestry for each haplotype (chr, pos, <sample>-h1, <sample>-h2, ...)
#   <output_prefix>_segments.tsv          per-sample ancestry segments (labels and lengths)
#   <output_prefix>_ancestry_summary.tab  per-sample ancestry proportion and segment statistics
set -euo pipefail

VCF=$1
PREFIX=$2
SCRIPT_DIR=$(dirname "$0")

# Step 1: per-site ancestry table
{
  echo -ne "chr\tpos\t"
  bcftools query -l "$VCF" | awk '{printf "%s-h1\t%s-h2\t", $1, $1}'
  echo ""
} > "${PREFIX}_msp.tsv"

# Keep sites with an integer ancestry call for every haplotype, sorted by position
bcftools query -f "%CHROM\t%POS[\t%AN1\t%AN2]\n" "$VCF" |
  awk '
    !/\t\.\t|\t\.$/ {
      valid = 1
      for (i = 3; i <= NF; i++) {
        if ($i !~ /^-?[0-9]+$/) { valid = 0; break }
      }
      if (valid) print
    }
  ' |
  sort -k2,2n -S 32G --parallel=8 >> "${PREFIX}_msp.tsv"

# Step 2: collapse sites into segments
python3 "${SCRIPT_DIR}/process_segments.py" "${PREFIX}_msp.tsv" "${PREFIX}_segments.tsv"

# Step 3: length-weighted ancestry proportions per sample
python3 "${SCRIPT_DIR}/ancestry_proportions.py" "${PREFIX}_segments.tsv" "${PREFIX}_ancestry_summary.tab"
