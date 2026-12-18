# Admixture mapping in the All of Us Research Program

Workflows from the Center for Admixture Science and Technology (CAST) used in:

Gonzalez Rivera WG, Liu Y, Mirmira T, Ma N, Kim J, D'Antonio M, Dube U, Frazer KA, Gymrek M. Admixture mapping identifies complex trait associations with local ancestry in the All of Us Research Program. *Cell Genomics* (2026).

* Paper: [Cell Genomics](https://www.cell.com/cell-genomics/fulltext/S2666-979X(26)00313-7)
* Preprint: [medRxiv](https://doi.org/10.64898/2025.12.29.25343152)

The study uses short-read whole-genome sequencing from the All of Us Controlled Tier Dataset v7.1 (ACAF callset). Local ancestry is inferred with GNOMIX and FLARE, and African and Native American local ancestry is tested for association with quantitative traits from electronic health records.

## Workflows

Folders are numbered in the order the analysis is run.

| Step | Folder | Description |
|---|---|---|
| 1 | [`01_sample_qc`](01_sample_qc/README.md) | Sample QC: outlier filtering on Ts/Tv, het/hom, indel ratio and singleton count; removal of related samples |
| 2 | [`02_subset_vcf`](02_subset_vcf/README.md) | Splits the ACAF VCF files into batches of 1,000 samples per chromosome |
| 3 | [`03_local_ancestry_gnomix`](03_local_ancestry_gnomix/README.md) | Local ancestry inference with GNOMIX (liftover to hg19, Beagle 5.4, pretrained GNOMIX models) and admixture mapping (`adm_gnomix_pipeline.py`) |
| 4 | [`04_local_ancestry_flare`](04_local_ancestry_flare/README.md) | Local ancestry inference with FLARE using a 1000 Genomes + HGDP reference panel; ancestry segments and global ancestry proportions |
| 5 | [`05_phenotypes`](05_phenotypes/README.md) | Quantitative trait preprocessing from the AoU EHR data |

Other folders:

* [`docker`](docker/README.md): Dockerfiles for the images used by the WDL tasks
* `utils`: helpers for submitting workflows with cromshell on the AoU workbench

## Repository layout

```
01_sample_qc/                compute_ratios.py, merge_batches.py, finish_sampleqc.py
02_subset_vcf/               subset_vcf_launcher.py, concatenate_batches_v2.py, wdl/
03_local_ancestry_gnomix/    gnomix_launcher.py, adm_gnomix_pipeline.py, dedup_ref_panel.sh, wdl/
04_local_ancestry_flare/     provision.sh, run_flare_chr1.sh, chunk_specific/, segments/, reference/, figures/
05_phenotypes/               aou_phenotype_preprocessing.py, process_phenotypes.py, quantitative_phenotypes.csv
docker/
utils/
```

## Requirements

All workflows run on the [All of Us Researcher Workbench](https://workbench.researchallofus.org/) with Controlled Tier access. The WDL workflows (steps 2 and 3) are submitted with cromshell:

```
git clone https://github.com/CAST-genomics/aou-admixture-mapping
cd aou-admixture-mapping/<step_folder>
../utils/configure-cromshell.py
```

See the README in each folder for details.

## Data availability

This study used data from the All of Us Research Program's Controlled Tier Dataset v7.1, available to authorized users on the Researcher Workbench.

## Related repositories

This repository contains the All of Us workflows from [CAST-genomics/cast-workflows](https://github.com/cast-genomics/cast-workflows).
