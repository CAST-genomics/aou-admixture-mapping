# Step 1: Sample QC

Scripts for sample-level QC of the AoU v7.1 short-read WGS data. The final list of samples passing QC is written to `${WORKSPACE_BUCKET}/samples/passing_samples_v7.1.csv`.

Run the scripts in this order:

1. `compute_ratios.py`: computes per-sample singleton count, insertion/deletion ratio, heterozygous/homozygous ratio and transition/transversion ratio with Hail (samples with call rate < 90% are excluded)
2. `merge_batches.py`: combines the per-batch output of `compute_ratios.py` into one file
3. `finish_sampleqc.py`: applies the QC filters and writes a two-column list (`person_id`, `sex_at_birth_Male`) of samples that pass

Intermediate files are stored in `${WORKSPACE_BUCKET}/sample_qc/`.

## Running `compute_ratios.py`

This script runs on the AoU workbench and requires a Dataproc cluster for Hail/Spark:

```
nohup python3 compute_ratios.py [num_batches] [batch_file_name] > output.log 2>&1 &
```

Samples are processed in batches of ~50k (5 batches by default). Each batch is run on a fresh cluster: after a batch finishes, recreate the cluster and change the loop to `for i in range(X, num_batches):`, where `X` is the next batch to run (0-indexed).

## QC filters

After all batches have finished, run `merge_batches.py` and then `finish_sampleqc.py`, which:

* removes samples more than 8 SD from the mean for any of the four QC metrics
* removes related samples flagged by All of Us (`relatedness_flagged_samples.tsv`), as described in [How the All of Us genomic data are organized](https://support.researchallofus.org/hc/en-us/articles/4614687617556-How-the-All-of-Us-Genomic-data-are-organized)
* removes samples flagged in the [v7.1 incremental data release](https://support.researchallofus.org/hc/en-us/articles/25646444720404-Incremental-Data-Release-for-v7-Genotyping-Array-and-Short-Read-Genomic-Data)
* keeps samples with sex at birth recorded as male or female
