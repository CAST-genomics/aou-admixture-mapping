# Admixture mapping on GNOMIX local ancestry (.msp) files
# Author: wgonzalezrivera

import warnings
warnings.filterwarnings("ignore")

import pandas as pd
import numpy as np
import statsmodels.api as sm
import argparse
import os
import csv
from concurrent.futures import ProcessPoolExecutor, as_completed

ancestry_pred_path = "gs://fc-aou-datasets-controlled/v7/wgs/short_read/snpindel/aux/ancestry/ancestry_preds.tsv"

def read_msp_file(filepath):
    with open(filepath, mode='r') as file:
        next(file)
        header = next(file).strip().split("\t")
        reader = csv.reader(file, delimiter='\t')
        rows = [row for row in reader]
    return header, rows

def convert_msp_to_dataframe(header, rows, pheno_file):
    pheno_file['person_id'] = pheno_file['person_id'].astype(str)
    pheno_person_id_set = set(pheno_file['person_id'])
    sample_indices = [i for i, item in enumerate(header) if item.split('.')[0] in pheno_person_id_set]
    consistent_data = [row[:6] + [row[i] for i in sample_indices] for row in rows if len(row) == len(header)]
    msp_df = pd.DataFrame(consistent_data, columns=header[:6] + [header[i] for i in sample_indices])
    return msp_df

def read_phenotype_path(phenotype: str) -> str:
    return phenotype

def read_phenotype_data(phenotype_file_path):
    return pd.read_csv(phenotype_file_path, sep=",")

def read_pca_data(ancestry_pred_path: str) -> pd.DataFrame:
    if ancestry_pred_path.startswith("gs://"):
        if not os.path.isfile("ancestry_preds.tsv"):
            os.system("gsutil -u ${GOOGLE_PROJECT} cp %s ." % ancestry_pred_path)
        ancestry_pred_path = "ancestry_preds.tsv"
    ancestry = pd.read_csv(ancestry_pred_path, sep="\t")
    ancestry.rename({"research_id": "person_id"}, axis=1, inplace=True)
    num_pcs = len(ancestry["pca_features"].values[0].split(","))
    pcols = [f"PC_{i}" for i in range(num_pcs)]
    ancestry[pcols] = ancestry["pca_features"].str.split(",", expand=True)
    ancestry[pcols] = ancestry[pcols].applymap(lambda x: float(x.replace("[", "").replace("]", "")))
    return ancestry[["person_id"] + ["ancestry_pred"] + pcols]

def read_ancestry_proportion_data(filepath: str) -> pd.DataFrame:
    df = pd.read_csv(filepath)
    df['person_id'] = df['person_id'].astype(str)
    return df

def transpose_and_format_df(df):
    transposed_df = df.T.iloc[6:].reset_index(drop=False)
    transposed_df.columns = ['person_id'] + list(transposed_df.columns[1:])
    return transposed_df

def apply_classic_admixture_mapping_and_group(transposed_df, K):
    mapped_df = transposed_df.copy()
    mapped_df.iloc[:, 1:] = mapped_df.iloc[:, 1:].astype(int)
    data = mapped_df.iloc[:, 1:].values

    if K == 0:
        data = (data == 0).astype(int)
    else:
        data = (data == K).astype(int)

    mapped_df.iloc[:, 1:] = data
    mapped_df['person_id'] = mapped_df['person_id'].str.split('.').str[0]
    mapped_grouped_df = mapped_df.groupby('person_id', sort=False).sum().reset_index()

    return mapped_grouped_df

def association_analysis(rfmix_data, phenotype_data, pca_data, original_df):
    phenotype_column_name = phenotype_data.columns[1]
    pca_columns = list(pca_data.columns[1:])
    
    phenotype_data['person_id'] = phenotype_data['person_id'].astype(str)
    pca_data['person_id'] = pca_data['person_id'].astype(str)
    rfmix_data['person_id'] = rfmix_data['person_id'].astype(str)
    
    merged_data = pd.merge(rfmix_data, phenotype_data, on="person_id")
    merged_data = pd.merge(merged_data, pca_data, on="person_id")
    
    X_covariates = merged_data[pca_columns]
    X_covariates = sm.add_constant(X_covariates)

    results = []
    y = merged_data[phenotype_column_name].values
    segment_columns = rfmix_data.columns[1:]
    
    for segment in segment_columns:
        segment_values = merged_data[segment].values.reshape(-1, 1)
        X = np.hstack([X_covariates, segment_values])
        
        model = sm.OLS(y, X).fit()

        p_value = model.pvalues[-1]
        beta = model.params[-1]
        se = model.bse[-1]
        r_squared = model.rsquared
        adj_r_squared = model.rsquared_adj

        results.append({
            'Genomic Segment': segment,
            'P-value': p_value,
            'Beta': beta,
            'SE': se,
            'R-squared': r_squared,
            'Adj. R-squared': adj_r_squared
        })

    results_df = pd.DataFrame(results)
    results_df['-log10(P-value)'] = -np.log10(results_df['P-value'])
    results_complete = pd.concat([original_df.iloc[:, :6], results_df], axis=1)
    
    return results_complete

def run_multiple_Ks_combined(K_list, transposed_df, phenotype_df, pca_df, msp_df, output_file):
    combined_results = pd.DataFrame()

    for K in K_list:
        print(f"Processing for K={K}...")
        
        mapped_df = apply_classic_admixture_mapping_and_group(transposed_df, K)
        convert_mapped_df = mapped_df.astype('int64')
        
        analysis_results = association_analysis(convert_mapped_df, phenotype_df, pca_df, msp_df)

        if combined_results.empty:
            combined_results = analysis_results.iloc[:, :7]

        analysis_results_k = analysis_results[
            ['Genomic Segment', '-log10(P-value)', 'Beta', 'SE', 'R-squared', 'Adj. R-squared']
        ].rename(
            columns={
                '-log10(P-value)': f'-log10(P-value)_K{K}',
                'Beta': f'Beta_K{K}',
                'SE': f'SE_K{K}',
                'R-squared': f'R-squared_K{K}',
                'Adj. R-squared': f'Adj-R-squared_K{K}'
            }
        )
        
        combined_results = pd.merge(combined_results, analysis_results_k, on='Genomic Segment', how='left')

    combined_results.to_csv(output_file, sep='\t', index=False)
    print(f"Combined results saved to {output_file}")

def process_chromosome(msp_file, phenotype_name, pca_df, ancestry_str, K_list, output_dir):
    print(f"Processing {phenotype_name} on {os.path.basename(msp_file)}")

    header, rows = read_msp_file(msp_file)
    rows = [row for row in rows if len(row) == len(header) and int(row[2]) - int(row[1]) <= 250000]

    phenotype_path = read_phenotype_path(phenotype_name)
    phenotype_df = read_phenotype_data(phenotype_path)
    
    phenotype_df['person_id'] = phenotype_df['person_id'].astype(str)
    pca_df['person_id'] = pca_df['person_id'].astype(str)

    # Covariates: phenotype file columns (age, sex) + PCs (+ ancestry proportions)
    pca_pheno_merge_df = pd.merge(phenotype_df, pca_df, on='person_id', how='inner')
    phenotype_dataframe = pca_pheno_merge_df[["person_id", "phenotype"]]
    pca_dataframe = pca_pheno_merge_df.drop(columns=['phenotype', 'ancestry_pred'])

    num_pcs = sum(col.startswith("PC_") for col in pca_dataframe.columns)

    msp_df = convert_msp_to_dataframe(header, rows, phenotype_df)
    
    transposed_msp_df = transpose_and_format_df(msp_df)

    msp_base_name = os.path.basename(msp_file).replace(".msp", "")
    
    pheno_basename = os.path.basename(phenotype_name).split('.')[0]
    
    output_file = os.path.join(
        output_dir,
        f"{ancestry_str}_{msp_base_name}_{pheno_basename}_PC{num_pcs}_association_results.txt"
    )

    run_multiple_Ks_combined(K_list, transposed_msp_df, phenotype_dataframe, pca_dataframe, msp_df, output_file)
    return output_file

def run_for_one_phenotype(phenotype_name, msp_files, max_pcs_number, ancestry_pred_choice, K_list, output_dir, admixture_prop_file=None, n_jobs=5):
    print("Reading PCA data...")
    pca_df = read_pca_data(ancestry_pred_path)
    if ancestry_pred_choice is not None:
        pca_df = pca_df[pca_df['ancestry_pred'] == ancestry_pred_choice]

    pc_columns = [col for col in pca_df.columns if col.startswith('PC_')][:max_pcs_number]
    cols_to_keep = ["person_id", "ancestry_pred"] + pc_columns
    pca_df = pca_df[cols_to_keep]

    if admixture_prop_file is not None:
        print("Reading ancestry proportions...")
        ancestry_prop_df = read_ancestry_proportion_data(admixture_prop_file)
        pca_df['person_id'] = pca_df['person_id'].astype(str)
        ancestry_prop_df['person_id'] = ancestry_prop_df['person_id'].astype(str)
        pca_df = pd.merge(pca_df, ancestry_prop_df, on='person_id', how='inner')
    else:
        print("No ancestry proportion file provided; using PCs only.")

    ancestry_str = ancestry_pred_choice if ancestry_pred_choice is not None else "all"

    with ProcessPoolExecutor(max_workers=n_jobs) as executor:
        futures = {
            executor.submit(process_chromosome, msp_file, phenotype_name, pca_df, ancestry_str, K_list, output_dir): msp_file
            for msp_file in msp_files
        }

        for future in as_completed(futures):
            msp_file = futures[future]
            try:
                res = future.result()
                print(f"Finished {phenotype_name} on {msp_file}: {res}")
            except Exception as e:
                print(f"Error on {msp_file}: {e}")

def main():
    parser = argparse.ArgumentParser(description='Run genomic analysis for one phenotype across multiple chromosomes.')
    parser.add_argument('--msp-files', nargs='+', required=True, help='List of MSP files (one per chromosome).')
    parser.add_argument('--phenotype', required=True, help='Full local path to the phenotype CSV file.')
    parser.add_argument('--ancestry-choice', type=str.lower, default=None, help='Optional: filter PCA/ancestry data by a specific ancestry (e.g., eur, afr, amr; case-insensitive)')
    parser.add_argument('--max-pcs', type=int, default=10, help='Number of PCs to use.')
    parser.add_argument('--K', type=int, nargs='+', required=True, help='List of K values.')
    parser.add_argument('--output-dir', required=True, help='Directory to save output files.')
    parser.add_argument('--jobs', type=int, default=8, help='Number of chromosomes to run in parallel.')
    parser.add_argument('--ancestry-prop-file', type=str, default=None, help='Optional: path to admixture ancestry proportions CSV file.')
    args = parser.parse_args()

    run_for_one_phenotype(
        phenotype_name=args.phenotype,
        msp_files=args.msp_files,
        ancestry_pred_choice=args.ancestry_choice,
        max_pcs_number=args.max_pcs,
        K_list=args.K,
        output_dir=args.output_dir,
        admixture_prop_file=args.ancestry_prop_file,
        n_jobs=args.jobs
    )

if __name__ == "__main__":
    main()
