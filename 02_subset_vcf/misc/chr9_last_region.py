#!/usr/bin/env python3

import json
import os

json_dict = json.loads(open("chr9concat.aou.json", "r").read())

# Use the separately subset chr9:130000000-138394717 region as the last file of each batch
for flist in json_dict["concatenate_batch_vcfs.batch_vcf_files"]:
	batchnum = flist[0].split("/")[-1].split("-")[0].replace("batch","")
	flist[-1] = os.environ["WORKSPACE_BUCKET"] + \
		"/subset_vcf/chr9_last_region/" + "batch%s-chr9-130000000-138394717.vcf.gz"%batchnum

with open("chr9concat.lastregion.aou.json", "w") as f:
	json.dump(json_dict, f, indent=4)

