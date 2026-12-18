#!/bin/bash
# Set up the AoU workbench environment for FLARE: FLARE, GNU Parallel and Java 21.
set -euo pipefail

# FLARE
wget -O flare.jar https://faculty.washington.edu/browning/flare.jar

# GNU Parallel
wget -qO parallel.tar.bz2 https://ftp.gnu.org/gnu/parallel/parallel-latest.tar.bz2
tar -xf parallel.tar.bz2
PARALLEL_DIR=$(find . -maxdepth 1 -type d -name "parallel-*")
PARALLEL_PATH="$PWD/$PARALLEL_DIR/src"
if [[ ! -x "$PARALLEL_PATH/parallel" ]]; then
    echo "GNU Parallel not found in $PARALLEL_PATH"
    exit 1
fi
export PATH="$PARALLEL_PATH:$PATH"
echo "export PATH=$PARALLEL_PATH:\$PATH" >> ~/.bashrc
parallel --version

# Java 21 (conda)
export LD_LIBRARY_PATH=/home/jupyter/miniconda/pkgs/libarchive-3.7.4-hfab0078_0/lib:${LD_LIBRARY_PATH:-}  # libarchive on the AoU workbench
export CONDA_PKGS_DIRS=$HOME/.conda_pkgs/
mkdir -p "$CONDA_PKGS_DIRS"
conda create -n java21_env openjdk=21 -y
conda init bash
source ~/.bashrc
conda activate java21_env
java -version
