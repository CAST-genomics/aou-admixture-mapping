import os
import pandas as pd
import subprocess
import sys

# Usage: python3 merge_batches.py [num_batches] [batch_file_name]
num_batches = 5  # ~50k samples per batch
batch_file_name = "wgs_ratios_batch"

if len(sys.argv) > 1:
    num_batches = int(sys.argv[1])
if len(sys.argv) > 2:
    batch_file_name = sys.argv[2]

bucket = os.getenv('WORKSPACE_BUCKET')

dfs = []
for i in range(num_batches):
    f_toread = batch_file_name+str(i)+".csv"
    subprocess.run("gsutil cp "+bucket+"/sample_qc/"+f_toread+" ./", shell=True, check=True)
    df = pd.read_csv(f_toread)
    dfs.append(df)

all_ratios = pd.concat(dfs)
all_ratios.to_csv("wgs_ratios_all.csv", index=False)
subprocess.run("gsutil cp wgs_ratios_all.csv "+bucket+"/sample_qc/", shell=True, check=True)
