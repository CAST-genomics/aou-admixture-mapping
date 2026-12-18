#!/usr/bin/env python3
"""
Per-sample ancestry summary from the segments file written by process_segments.py.

For each ancestry, reports the proportion of the genome (segment length-weighted),
the mean and median segment length, and the number of segments.

Usage: ./ancestry_proportions.py <segments.tsv> <output.tab>
"""

import argparse
from collections import defaultdict

import numpy as np
import pandas as pd

# Ancestry codes as listed in the ##ANCESTRY header line of the FLARE output
NUM_TO_POP = {0: "MIDDLE_EAST", 1: "AMERICA", 2: "EUR", 3: "EAS", 4: "SAS", 5: "AFR"}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("segments_file", help="Segments file from process_segments.py")
    parser.add_argument("output_file", help="Output file")
    args = parser.parse_args()

    df = pd.read_csv(args.segments_file, sep="\t")
    df["Lengths"] = df["Lengths"].apply(lambda x: list(map(int, x.split(","))) if isinstance(x, str) else [int(x)])

    samp_to_segments = defaultdict(lambda: [[], []])
    for _, row in df.iterrows():
        labels = row["Labels"].split(",") if isinstance(row["Labels"], str) else [str(row["Labels"])]
        samp_to_segments[row["Sample"]][0].extend(labels)
        samp_to_segments[row["Sample"]][1].extend(row["Lengths"])

    with open(args.output_file, "w") as f:
        header = ["SAMPLE"]
        for pop in NUM_TO_POP.values():
            header.extend([f"{pop}-{metric}" for metric in ["perc", "len_mean", "len_median", "num_segments"]])
        f.write("\t".join(header) + "\n")

        for sample, (labels, lengths) in samp_to_segments.items():
            outitems = [sample]
            total_len = sum(lengths)
            for num in NUM_TO_POP:
                popsegs = [lengths[i] for i in range(len(labels)) if labels[i] == str(num)]
                if len(popsegs) == 0:
                    outitems.extend([0, "NA", "NA", 0])
                    continue
                outitems.extend([sum(popsegs) / total_len, np.mean(popsegs), np.median(popsegs), len(popsegs)])
            f.write("\t".join(map(str, outitems)) + "\n")

    print(f"File saved: {args.output_file}")


if __name__ == "__main__":
    main()
