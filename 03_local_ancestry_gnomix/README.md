# Step 3: Local ancestry inference and admixture mapping with GNOMIX

GNOMIX local ancestry inference and admixture mapping (`adm_gnomix_pipeline.py`). For each 1,000-sample batch from [Step 2](../02_subset_vcf/README.md), the WDL (`wdl/gnomix.wdl`, wrapped by `wdl/local_ancestry.wdl`):

1. Lifts the batch over from GRCh38 to hg19 with the bcftools `+liftover` plugin, because the pretrained GNOMIX models are on hg19
2. Phases and imputes with Beagle 5.4 against the 1000 Genomes Phase 3 reference
3. Splits the batch into 100-sample VCFs
4. Runs GNOMIX with its pretrained models (`phase=False`)
5. Merges the per-batch `.msp` files into one file per chromosome

| File | Description |
|---|---|
| `gnomix_launcher.py` | Builds the WDL inputs and submits the job with cromshell |
| `wdl/local_ancestry.wdl` | Top-level workflow: scatters over batches and merges the outputs |
| `wdl/gnomix.wdl` | Per-batch tasks: liftover, Beagle, split, GNOMIX, merge |
| `adm_gnomix_pipeline.py` | Admixture mapping: tests each GNOMIX window for association between local ancestry dosage and a phenotype (see [Admixture mapping](#admixture-mapping)) |
| `dedup_ref_panel.sh` | Removes duplicate markers from the 1000G reference VCFs (used for chr8, 12, 14 and 17) |
| `tests/` | Small sample batches for testing |

## Setup

This must be run on the All of Us workbench. You must have launched both an analysis and cromshell environment. This also requires having run the [`02_subset_vcf`](../02_subset_vcf/README.md) workflow to generate batch VCFs at `${WORKSPACE_BUCKET}/acaf_batches/chr${chrom}`.

```
git clone https://github.com/CAST-genomics/aou-admixture-mapping
cd aou-admixture-mapping/03_local_ancestry_gnomix
../utils/configure-cromshell.py
```

## Test

```
chrom=11; ./gnomix_launcher.py \
  --name gnomix-chr${chrom} \
  --vcfdir ${WORKSPACE_BUCKET}/acaf_batches/chr${chrom} \
  --chrom ${chrom} \
  --max-batches 2 
```

## Full chromosome

```
chrom=11; ./gnomix_launcher.py \
  --name gnomix-chr${chrom} \
  --vcfdir ${WORKSPACE_BUCKET}/acaf_batches/chr${chrom} \
  --chrom ${chrom}
```

## Copy outputs to the workspace bucket

```
# Get msp/fb files and copy to ${WORKSPACE_BUCKET}/gnomix/outputs/
cromshell list-outputs $jobid

# Keep the phased Beagle VCFs
gsutil ls -r ${WORKSPACE_BUCKET}/cromwell-execution/local_ancestry/$jobid/* | grep vcf | grep phased | xargs -n1 -I% -P1 sh -c "gsutil mv % ${WORKSPACE_BUCKET}/beagle_hg19/chr${chrom}/"
```

## Admixture mapping

`adm_gnomix_pipeline.py` runs admixture mapping on the merged GNOMIX `.msp` files, one phenotype at a time and several chromosomes in parallel.

For each window and each ancestry label `K`, it:

1. Counts each person's copies of ancestry `K` (dosage 0/1/2), summing the two haplotypes (`<id>.0`, `<id>.1`)
2. Fits an OLS regression (statsmodels): `phenotype ~ dosage + covariates`
3. Reports beta, SE, −log10 P, R² and adjusted R² for the dosage term

**Covariates:** every column of the phenotype file other than `person_id` and `phenotype` (normally `age` and `sex_at_birth_Male` from [Step 5](../05_phenotypes/README.md)), plus the first `--max-pcs` PCs from the AoU `ancestry_preds.tsv`. You can add global ancestry proportions with `--ancestry-prop-file`.

### Usage

Run on the AoU workbench after [Step 5](../05_phenotypes/README.md) has produced the phenotype file:

```
python3 adm_gnomix_pipeline.py \
  --msp-files chr1.msp chr2.msp ... chr22.msp \
  --phenotype ALT_phenocovar.csv \
  --K 0 4 \
  --ancestry-choice amr \
  --max-pcs 10 \
  --jobs 8 \
  --output-dir results/
```

| Argument | Description |
|---|---|
| `--msp-files` | GNOMIX `.msp` files, usually one per chromosome |
| `--phenotype` | Local path to a `*_phenocovar.csv` file (columns `person_id`, `phenotype`, `age`, `sex_at_birth_Male`, ...) |
| `--K` | Ancestry label codes to test, as listed in the `#Subpopulation order/codes` line of the `.msp` header (e.g. the AFR and NAT codes) |
| `--ancestry-choice` | Restrict to one AoU predicted ancestry group (`afr`, `amr`, `eur`, ...). Case-insensitive: `AMR` and `amr` both work. Leave it out for the pooled analysis. |
| `--max-pcs` | Number of PCs to use as covariates (default 10) |
| `--ancestry-prop-file` | Optional CSV of global ancestry proportions (with `person_id`) to add as covariates |
| `--jobs` | Number of `.msp` files to process in parallel (default 8) |
| `--output-dir` | Output directory |

Output: one tab-separated file per `.msp` file, named `{ancestry}_{msp}_{phenotype}_PC{n}_association_results.txt`. It contains the six window columns from the `.msp` (chromosome, start/end in bp and cM, SNP count) followed by `-log10(P-value)_K{K}`, `Beta_K{K}`, `SE_K{K}`, `R-squared_K{K}` and `Adj-R-squared_K{K}` for each `K`.
