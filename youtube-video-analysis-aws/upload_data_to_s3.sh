#!/usr/bin/env bash
set -euo pipefail

# Set RAW_BUCKET before running, for example:
# export RAW_BUCKET="youtube-analysis-raw-123456789012"
: "${RAW_BUCKET:?Set RAW_BUCKET to your raw-data S3 bucket name before running.}"

# Upload YouTube category reference JSON files.
aws s3 cp . "s3://${RAW_BUCKET}/youtube/raw_statistics_reference_data/" \
  --recursive --exclude "*" --include "*.json"

# Upload regional CSV files using Hive-style region partitions.
declare -A FILES=(
  [ca]="CAvideos.csv"
  [de]="DEvideos.csv"
  [fr]="FRvideos.csv"
  [gb]="GBvideos.csv"
  [in]="INvideos.csv"
  [jp]="JPvideos.csv"
  [kr]="KRvideos.csv"
  [mx]="MXvideos.csv"
  [ru]="RUvideos.csv"
  [us]="USvideos.csv"
)

for region in "${!FILES[@]}"; do
  file="${FILES[$region]}"
  if [[ -f "$file" ]]; then
    aws s3 cp "$file" "s3://${RAW_BUCKET}/youtube/raw_statistics/region=${region}/"
  else
    echo "Skipping missing file: $file"
  fi
done
