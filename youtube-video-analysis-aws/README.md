# YouTube Video Analysis using AWS

A compact AWS data analytics project for exploring trending YouTube video data across multiple countries. The project stores raw CSV/JSON data in Amazon S3, cleans and converts it to Parquet with AWS Glue and Lambda, joins video data with category reference data, and provides Amazon Athena queries for analysis.

> This repository contains the pipeline code and analysis queries for a minor project. AWS execution screenshots are intentionally not included; add screenshots from your own AWS account after you run the pipeline.

## Objective

The objective is to analyze trending YouTube videos and answer simple questions such as:

- Which video categories receive the most views?
- Which channels appear most strongly in trending data?
- Which categories have the highest engagement?
- How does performance differ across regions?
- Which trending videos receive the most likes?

## Architecture

![YouTube Analytics AWS Architecture](architecture/architecture.svg)

**Flow:** Kaggle dataset → Amazon S3 raw zone → AWS Lambda / AWS Glue → Parquet cleaned data → joined analytics dataset → Amazon Athena → optional Amazon QuickSight dashboard.

## AWS Services

- **Amazon S3** — stores raw, cleaned, and analytics datasets.
- **AWS Lambda** — converts YouTube category JSON files into a clean Parquet dataset.
- **AWS Glue** — cleans regional CSV files, stores Parquet output, and joins video records with category data.
- **AWS Glue Data Catalog** — stores table metadata used by Glue and Athena.
- **Amazon Athena** — runs SQL queries directly against the analytics data in S3.
- **Amazon QuickSight** — optional visualization layer for charts and dashboards.

## Dataset

The project uses the public **Trending YouTube Video Statistics** dataset from Kaggle. It contains regional CSV files with fields such as video title, channel, views, likes, comments, publish time, category ID, and trending date. Category reference information is provided in JSON files.

Dataset: `https://www.kaggle.com/datasets/datasnaek/youtube-new`

## Project Structure

```text
youtube-video-analysis-aws/
├── README.md
├── .gitignore
├── lambda_function.py
├── youtube_csv_to_parquet.py
├── youtube_build_analytics.py
├── upload_data_to_s3.sh
├── architecture/
│   └── architecture.svg
└── sql/
    └── analysis_queries.sql
```

## Standard Resource Names

Use the following names to keep the project consistent:

| Resource | Suggested name |
|---|---|
| Raw S3 bucket | `youtube-analysis-raw-<account-id>` |
| Cleaned S3 bucket | `youtube-analysis-cleaned-<account-id>` |
| Analytics S3 bucket | `youtube-analysis-analytics-<account-id>` |
| Cleaned Glue database | `youtube_cleaned_db` |
| Video table | `youtube_videos` |
| Category table | `youtube_categories` |
| Analytics Glue database | `youtube_analytics_db` |
| Analytics table | `youtube_video_analytics` |

S3 bucket names must be globally unique, so replace `<account-id>` with your own lowercase/number-based suffix.

## Workflow

### 1. Upload raw data

Download the Kaggle dataset, place the regional CSV and category JSON files in one local folder, and set your raw bucket name:

```bash
export RAW_BUCKET="youtube-analysis-raw-123456789012"
./upload_data_to_s3.sh
```

The script uploads CSV files using region partitions such as:

```text
s3://<raw-bucket>/youtube/raw_statistics/region=in/INvideos.csv
```

and category JSON files to:

```text
s3://<raw-bucket>/youtube/raw_statistics_reference_data/
```

### 2. Process category JSON with Lambda

Configure `lambda_function.py` as an S3-triggered Lambda function for category JSON uploads. The function requires the AWS SDK for pandas (`awswrangler`) Lambda layer.

Environment variables:

```text
CLEANED_BUCKET=<your-cleaned-bucket>
CATEGORY_PREFIX=youtube/category_reference
GLUE_DATABASE=youtube_cleaned_db
GLUE_TABLE=youtube_categories
WRITE_MODE=overwrite_partitions
```

The Lambda function reads the category JSON, keeps the useful category fields, and writes a Parquet dataset registered as `youtube_cleaned_db.youtube_categories`.

### 3. Convert video CSV files to Parquet

Create an AWS Glue Python/Spark job using `youtube_csv_to_parquet.py` and pass:

```text
--RAW_BUCKET=<your-raw-bucket>
--CLEANED_BUCKET=<your-cleaned-bucket>
```

The output is written to:

```text
s3://<cleaned-bucket>/youtube/videos/
```

Run an AWS Glue crawler over this location and create the table:

```text
youtube_cleaned_db.youtube_videos
```

### 4. Build the analytics dataset

Create another Glue job using `youtube_build_analytics.py` and pass:

```text
--CLEANED_DATABASE=youtube_cleaned_db
--VIDEO_TABLE=youtube_videos
--CATEGORY_TABLE=youtube_categories
--ANALYTICS_BUCKET=<your-analytics-bucket>
--ANALYTICS_DATABASE=youtube_analytics_db
--ANALYTICS_TABLE=youtube_video_analytics
```

This joins video records with category names using `category_id` and `region`, preventing category rows from different countries from being mixed, and writes the final Parquet dataset to the analytics S3 bucket.

### 5. Analyze with Athena

Open `sql/analysis_queries.sql` and run the included queries in Amazon Athena.

The five included analyses are:

1. Top video categories by total views.
2. Top channels by total views.
3. Average engagement rate by category.
4. Regional comparison of views and likes.
5. Most-liked trending videos.

## Analysis

The analytics table combines video-level metrics with human-readable category names. Athena can therefore be used to compare categories, channels, regions, total views, likes, comments, and simple engagement rates without downloading the processed dataset locally.

## Results

This repository does not include fabricated execution results or dashboard screenshots. After running the pipeline in your AWS account, save 2–3 screenshots showing:

- the final Athena table/query result,
- one or two analysis queries, and
- an optional QuickSight dashboard.

Those screenshots can be added under an `images/` folder and referenced here.

## Security Notes

- No AWS access keys or secret keys are stored in this repository.
- Use IAM roles for Lambda and Glue permissions.
- Keep `.env`, local AWS configuration, keys, source CSV files, and generated Parquet data out of Git.
- Use only the minimum S3, Glue, and CloudWatch permissions required by each service.

## Notes

This is intentionally a small data-analysis project rather than a production application. It focuses on the basic AWS analytics workflow: storage, transformation, cataloging, SQL analysis, and optional visualization.
