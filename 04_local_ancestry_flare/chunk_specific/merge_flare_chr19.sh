#!/bin/bash

# chr19: merge the FLARE .anc.vcf.gz chunk files.
# The END INFO header line is added to each file before running bcftools merge.

set -euo pipefail

# Output merged VCF
OUTPUT_VCF="flare_output.seperated-ancestry-run-acaf-unrelated.chr19.merged.anc.vcf.gz"

# Temporary directory for the updated files
TEMP_DIR="tmp_merge_final"
mkdir -p "$TEMP_DIR"

# List of .anc.vcf.gz files to merge
VCF_LIST="$TEMP_DIR/vcf_list.txt"
find ancestry-flare-EUR-run ancestry-flare-AMR-run ancestry-flare-AFR-run -name "*.anc.vcf.gz" | sort -V > "$VCF_LIST"
echo "flare_output.six-ancestry-acaf-unrelated-EAS.chr19.anc.vcf.gz" >> "$VCF_LIST"
echo "flare_output.six-ancestry-acaf-unrelated-MID.chr19.anc.vcf.gz" >> "$VCF_LIST"
echo "flare_output.six-ancestry-acaf-unrelated-SAS.chr19.anc.vcf.gz" >> "$VCF_LIST"

echo "Merging the following VCF files:"
cat "$VCF_LIST"

MODIFIED_VCFS=()

# Add the END header line if it is missing, then compress and index
while read -r vcf; do
    base=$(basename "$vcf" .vcf.gz)
    mod_vcf_gz="$TEMP_DIR/${base}.updated.vcf.gz"

    (
        bcftools view -h "$vcf" | \
        awk 'BEGIN { inserted=0 }
             /^##INFO=<ID=END,/ { inserted=1 }
             /^#CHROM/ && inserted==0 {
                 print "##INFO=<ID=END,Number=1,Type=Integer,Description=\"End position of the variant\">"
                 inserted=1
             }
             { print }'

        bcftools view -H "$vcf"
    ) | bgzip -c > "$mod_vcf_gz"

    tabix -f -p vcf "$mod_vcf_gz"

    MODIFIED_VCFS+=("$mod_vcf_gz")
done < "$VCF_LIST"

# Merge
printf "%s\n" "${MODIFIED_VCFS[@]}" > "$TEMP_DIR/modified_vcf_list.txt"
bcftools merge --file-list "$TEMP_DIR/modified_vcf_list.txt" -Oz -o "$OUTPUT_VCF"

bcftools index --tbi "$OUTPUT_VCF"

echo "Merged VCF: $OUTPUT_VCF"
