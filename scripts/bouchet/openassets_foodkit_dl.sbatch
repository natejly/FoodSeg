#!/bin/bash
#SBATCH -J oa_foodkit_dl
#SBATCH -p day
#SBATCH -c 1
#SBATCH --mem=4G
#SBATCH -t 06:00:00
#SBATCH --nice=300
#SBATCH -o /nfs/roberts/scratch/cpsc4900/cpsc4900_njl36/openassets/logs/foodkit_dl_%j.log
# Foodkit / VolE (figshare 10.6084/m9.figshare.31158847, CC BY 4.0), anonymous download, resumable.
# Re-run to resume. Untrusted archive: only downloaded and checksummed here, never extracted by this script.
set -u
S=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36
D=$S/realval/foodkit/download
mkdir -p "$D"
cd "$D"
URL=https://ndownloader.figshare.com/files/61402003
EXPECT_MD5=a1b3bdc6f24c39df459b45c9dc8f2c49
EXPECT_SIZE=9401102652
for i in 1 2 3 4 5; do
  wget -c -q --user-agent="Mozilla/5.0 (X11; Linux x86_64)" -O FoodKit_dataset.zip "$URL" && break
  echo "wget attempt $i failed rc=$?"; sleep 30
done
SZ=$(stat -c %s FoodKit_dataset.zip)
echo "size=$SZ expect=$EXPECT_SIZE"
md5sum FoodKit_dataset.zip | tee FoodKit_dataset.zip.md5
sha256sum FoodKit_dataset.zip | tee FoodKit_dataset.zip.sha256
if [ "$(cut -d' ' -f1 FoodKit_dataset.zip.md5)" = "$EXPECT_MD5" ]; then echo MD5_OK; else echo MD5_MISMATCH; fi
