# Step 2: Split ACAF VCF files into sample batches

These workflows split the AoU ACAF VCF files into batches of 1,000 samples per chromosome. The batch VCFs are the input to [Step 3](../03_local_ancestry_gnomix/README.md).

The steps below launch the following workflows with cromshell:

* `wdl/subset_vcf.wdl`: creates one VCF per sample batch per 10 Mb region
* `wdl/concatenate_batch_vcfs.wdl`: concatenates the regions of each batch into one VCF per batch per chromosome

## Subset VCF: Launch jobs

Before running you will need to:
* Run the tasks under "Setup" below (only needed once)
* Start an All of Us analysis environment and go to the terminal
* Start the All of Us cromshell environment
* From the analysis environment terminal, clone this repository and configure cromshell:

```
git clone https://github.com/CAST-genomics/aou-admixture-mapping/
cd aou-admixture-mapping/02_subset_vcf
../utils/configure-cromshell.py
```

To launch a job for one chromosome (these are large jobs, so run one chromosome at a time):

```
# Run subset VCF
chrom=XXX # e.g. chrom=11
./subset_vcf_launcher.py --chrom ${chrom} --name chr${chrom} # copy the jobid to $jobid
cromshell alias $jobid subset-vcf-chr${chrom}

# Concatenate the subsets
./concatenate_batches_v2.py subset-vcf-chr${chrom} chr${chrom} # copy the jobid to $concatjobid
cromshell alias $concatjobid concat-vcf-chr${chrom}

# Upload to ${WORKSPACE_BUCKET}/acaf_batches/chr${chrom}
cromshell -mc list-outputs -j concat-vcf-chr${chrom} | \
	python -c "import json, sys; data=json.load(sys.stdin); [sys.stdout.write(item+'\n') for item in data['concatenate_batch_vcfs.vcf_outputs']+data['concatenate_batch_vcfs.vcf_indices']]" | \
	xargs -n1 -I% -P1 sh -c "gsutil mv % ${WORKSPACE_BUCKET}/acaf_batches/chr${chrom}/"
```

For large chromosomes, run the concatenation in two parts by giving a batch range, e.g.:

```
./concatenate_batches_v2.py subset-vcf-chr${chrom} chr${chrom} 0 100
./concatenate_batches_v2.py subset-vcf-chr${chrom} chr${chrom} 100 246
```

## Setup

Run these steps once from the terminal. They:

* split the samples into batches of 1,000
* create the groups file used by `bcftools +split` (`aou_sample_groups.txt`)
* create the 10 Mb regions that are processed one at a time

### Set up group batches

`aou_sample_list.txt` is the list of all sample IDs in the ACAF VCF files, one per line.

```
# Set up groups file for batches of 1000
gsutil cp ${WORKSPACE_BUCKET}/samples/aou_sample_list.txt .
mkdir batches
split -l 1000 aou_sample_list.txt batches/batch
counter=1
for file in batches/batch*
do
    mv "$file" "batches/batch$counter"
    ((counter++))
done

# Make full group set
for file in batches/batch*
do
	batchname=$(basename $file)
	cat $file | awk -v"prefix=$batchname" '{print $1 "\t-\t"prefix}'
done > aou_sample_groups.txt
gsutil cp aou_sample_groups.txt ${WORKSPACE_BUCKET}/subset_vcf/metadata/aou_sample_groups.txt

# Make small group set
cat aou_sample_groups.txt | awk '($3=="batch1" || $3=="batch2")' > aou_sample_groups_test.txt
gsutil cp aou_sample_groups_test.txt ${WORKSPACE_BUCKET}/subset_vcf/metadata/aou_sample_groups_test.txt
```

### Set up region batches
```
bedtools makewindows -g hg38.txt -w 10000000 > genome_windows.bed
for chrom in $(seq 1 22)
do
	cat genome_windows.bed | grep -w "chr"${chrom} | awk '{print $1 ":" $2 "-"$3}' > regions_chr${chrom}.txt
	gsutil cp regions_chr${chrom}.txt ${WORKSPACE_BUCKET}/subset_vcf/metadata/regions_chr${chrom}.txt
done
```

### chr9 last region

The last region of chr9 (chr9:130000000-138394717) is subset directly with bcftools and then added to the chr9 concatenation:

```
# Subset the region and split it into batches
bcftools view -Oz -o tmp.vcf.gz -r chr9:130000000-138394717 ${WGS_ACAF_THRESHOLD_VCF_PATH}/acaf_threshold.chr9.vcf.bgz
tabix -f -p vcf tmp.vcf.gz
bcftools plugin split tmp.vcf.gz -G renamed_sample_groups.txt -Oz -o .

for f in batch*.vcf.gz
do
	tabix -p vcf $f
	gsutil cp $f ${WORKSPACE_BUCKET}/subset_vcf/chr9_last_region/
	gsutil cp $f.tbi ${WORKSPACE_BUCKET}/subset_vcf/chr9_last_region/
done

# Add the region to the chr9 concatenation inputs
./misc/chr9_last_region.py

# Launch
cromshell submit \
	wdl/concatenate_batch_vcfs.wdl \
	chr9concat.lastregion.aou.json \
	-op chr9concat.aou.options.json
```