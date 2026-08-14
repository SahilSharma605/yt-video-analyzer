"""AWS Lambda function for converting YouTube category JSON files to Parquet.

The function is designed to be triggered by an S3 ObjectCreated event for a
category reference JSON file. It extracts the useful category fields, stores
them as Parquet in the cleaned S3 bucket, and updates the AWS Glue catalog.
"""

import json
import logging
import os
import re
import urllib.parse

import awswrangler as wr
import boto3
import pandas as pd

LOGGER = logging.getLogger()
LOGGER.setLevel(logging.INFO)
S3_CLIENT = boto3.client("s3")

CLEANED_BUCKET = os.environ["CLEANED_BUCKET"]
CATEGORY_PREFIX = os.environ.get("CATEGORY_PREFIX", "youtube/category_reference")
GLUE_DATABASE = os.environ.get("GLUE_DATABASE", "youtube_cleaned_db")
GLUE_TABLE = os.environ.get("GLUE_TABLE", "youtube_categories")
WRITE_MODE = os.environ.get("WRITE_MODE", "overwrite_partitions")


def lambda_handler(event, context):
    """Process one S3 category JSON object and write a cleaned Parquet dataset."""
    record = event["Records"][0]["s3"]
    source_bucket = record["bucket"]["name"]
    source_key = urllib.parse.unquote_plus(record["object"]["key"])
    source_uri = f"s3://{source_bucket}/{source_key}"

    LOGGER.info("Processing category file: %s", source_uri)

    try:
        response = S3_CLIENT.get_object(Bucket=source_bucket, Key=source_key)
        payload = json.loads(response["Body"].read().decode("utf-8"))
        items = payload.get("items", [])

        if not items:
            raise ValueError("No category records were found in the input JSON file.")

        categories = pd.json_normalize(items)

        file_name = os.path.basename(source_key)
        region_match = re.match(r"([A-Za-z]{2})[_-]", file_name)
        if not region_match:
            raise ValueError(
                "Could not determine region from category filename. "
                "Expected a name such as IN_category_id.json."
            )
        region = region_match.group(1).lower()
        categories = categories.rename(
            columns={
                "id": "category_id",
                "snippet.title": "category_title",
                "snippet.assignable": "assignable",
                "snippet.channelId": "channel_id",
            }
        )

        required_columns = ["category_id", "category_title"]
        missing = [column for column in required_columns if column not in categories.columns]
        if missing:
            raise ValueError(f"Missing expected category columns: {missing}")

        keep_columns = [
            column
            for column in ["category_id", "category_title", "assignable", "channel_id"]
            if column in categories.columns
        ]
        categories = categories[keep_columns]
        categories["region"] = region
        categories["category_id"] = pd.to_numeric(
            categories["category_id"], errors="coerce"
        ).astype("Int64")
        categories = categories.dropna(subset=["category_id"]).drop_duplicates(
            subset=["category_id"]
        )

        destination = f"s3://{CLEANED_BUCKET}/{CATEGORY_PREFIX.strip('/')}/"
        result = wr.s3.to_parquet(
            df=categories,
            path=destination,
            dataset=True,
            database=GLUE_DATABASE,
            table=GLUE_TABLE,
            mode=WRITE_MODE,
            partition_cols=["region"],
        )

        LOGGER.info("Wrote %d category records to %s", len(categories), destination)
        return {
            "statusCode": 200,
            "recordsProcessed": len(categories),
            "destination": destination,
            "paths": result.get("paths", []),
        }
    except Exception:
        LOGGER.exception("Failed to process %s", source_uri)
        raise
