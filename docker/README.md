# Docker images

Each directory contains:

* `Dockerfile` to build the relevant docker image
* `Makefile` to build and push the image. `make build` builds, `make push` pushes.

Images are pushed to our `gcr.io/ucsd-medicine-cast` repository.

| Image | Used by |
|---|---|
| `bcftools-gcs` | [`02_subset_vcf`](../02_subset_vcf/README.md) (subsetting and concatenating batches) and [`03_local_ancestry_gnomix`](../03_local_ancestry_gnomix/README.md) (merging `.msp` files) |
| `bcftools-gcs-plugins` | [`03_local_ancestry_gnomix`](../03_local_ancestry_gnomix/README.md): bcftools 1.20 with the `+liftover` plugin (GRCh38 to hg19) and `+split` |
| `beagle` | [`03_local_ancestry_gnomix`](../03_local_ancestry_gnomix/README.md): Beagle 5.4 phasing and imputation |
| `gnomix` | [`03_local_ancestry_gnomix`](../03_local_ancestry_gnomix/README.md): GNOMIX local ancestry inference |
