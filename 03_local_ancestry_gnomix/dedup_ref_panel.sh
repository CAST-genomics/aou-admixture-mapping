#!/bin/bash

# Remove duplicate markers from the 1000 Genomes reference panel.
# Used for chr8, 12, 14 and 17.
# Usage: ./dedup_ref_panel.sh <chrom>

chrom=$1

gsutil cp ${WORKSPACE_BUCKET}/gnomix/resources/ALL.chr${chrom}.phase3_shapeit2_mvncall_integrated_v5b.20130502.genotypes.vcf.gz .

bcftools norm -d all -Oz \
	-o ALL.chr${chrom}.phase3_shapeit2_mvncall_integrated_v5b.20130502.genotypes-dedup.vcf.gz \
	ALL.chr${chrom}.phase3_shapeit2_mvncall_integrated_v5b.20130502.genotypes.vcf.gz
tabix -p vcf ALL.chr${chrom}.phase3_shapeit2_mvncall_integrated_v5b.20130502.genotypes-dedup.vcf.gz

gsutil cp ALL.chr${chrom}.phase3_shapeit2_mvncall_integrated_v5b.20130502.genotypes-dedup.vcf.gz ${WORKSPACE_BUCKET}/gnomix/resources/
gsutil cp ALL.chr${chrom}.phase3_shapeit2_mvncall_integrated_v5b.20130502.genotypes-dedup.vcf.gz.tbi ${WORKSPACE_BUCKET}/gnomix/resources/