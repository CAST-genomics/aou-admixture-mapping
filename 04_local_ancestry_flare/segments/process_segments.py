#!/usr/bin/env python3
"""
Collapse per-site FLARE ancestry calls into contiguous segments for each sample.

Input: tab-separated file with columns chr, pos, <sample>-h1, <sample>-h2, ... (sorted by pos)
Output: tab-separated file with columns Sample, Labels, Lengths, where Labels and Lengths
are comma-separated lists of segment ancestry codes and segment lengths (bp), over both haplotypes.

Usage: ./process_segments.py <input.tsv> <output.tsv>
"""
import argparse


def process_segments(input_file, output_file):
    cols_to_samp = {}
    samp_to_segments = {}  # sample -> [segment labels, segment lengths]

    with open(input_file, "r") as f:
        header = f.readline().strip().split("\t")
        for i in range(2, len(header)):
            sample, hap = header[i].split("-")
            cols_to_samp[i] = sample
            if sample not in samp_to_segments:
                samp_to_segments[sample] = [[], []]

        prev_starts = [None] * len(header)
        prev_labels = [-1] * len(header)

        for line in f:
            row = line.strip().split("\t")
            current_pos = int(row[1])
            for col in range(2, len(header)):
                current_label = int(row[col])
                if prev_starts[col] is None:
                    prev_starts[col] = current_pos
                    prev_labels[col] = current_label
                elif current_label != prev_labels[col]:
                    # Label changed: close the previous segment
                    seg_start = prev_starts[col]
                    seg_end = current_pos - 1
                    seg_length = seg_end - seg_start + 1
                    if seg_length < 0:
                        raise ValueError(f"Negative segment length {seg_length} for sample {cols_to_samp[col]}")
                    samp_to_segments[cols_to_samp[col]][0].append(prev_labels[col])
                    samp_to_segments[cols_to_samp[col]][1].append(seg_length)
                    prev_starts[col] = current_pos
                    prev_labels[col] = current_label

    # Close the last segment of each haplotype
    for col in range(2, len(header)):
        seg_length = current_pos - prev_starts[col] + 1
        samp_to_segments[cols_to_samp[col]][0].append(prev_labels[col])
        samp_to_segments[cols_to_samp[col]][1].append(seg_length)

    with open(output_file, "w") as f:
        f.write("Sample\tLabels\tLengths\n")
        for sample, (labels, lengths) in samp_to_segments.items():
            f.write(f"{sample}\t{','.join(map(str, labels))}\t{','.join(map(str, lengths))}\n")

    print(f"Results saved to {output_file}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Collapse per-site FLARE ancestry calls into segments.")
    parser.add_argument("input_file", help="Per-site ancestry TSV (from get_flare_segments.sh)")
    parser.add_argument("output_file", help="Output segments TSV")
    args = parser.parse_args()
    process_segments(args.input_file, args.output_file)
