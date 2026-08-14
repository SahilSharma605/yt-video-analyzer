"""AWS Glue job: clean regional YouTube CSV files and store them as Parquet."""

import sys

from awsglue.context import GlueContext
from awsglue.job import Job
from awsglue.transforms import ApplyMapping
from awsglue.utils import getResolvedOptions
from pyspark.context import SparkContext

ARGS = getResolvedOptions(sys.argv, ["JOB_NAME", "RAW_BUCKET", "CLEANED_BUCKET"])

spark_context = SparkContext()
glue_context = GlueContext(spark_context)
job = Job(glue_context)
job.init(ARGS["JOB_NAME"], ARGS)

raw_path = f"s3://{ARGS['RAW_BUCKET']}/youtube/raw_statistics/"
cleaned_path = f"s3://{ARGS['CLEANED_BUCKET']}/youtube/videos/"

raw_videos = glue_context.create_dynamic_frame.from_options(
    connection_type="s3",
    format="csv",
    connection_options={"paths": [raw_path], "recurse": True},
    format_options={
        "withHeader": True,
        "separator": ",",
        "quoteChar": '"',
        "optimizePerformance": False,
    },
    transformation_ctx="raw_videos",
)

clean_videos = ApplyMapping.apply(
    frame=raw_videos,
    mappings=[
        ("video_id", "string", "video_id", "string"),
        ("trending_date", "string", "trending_date", "string"),
        ("title", "string", "title", "string"),
        ("channel_title", "string", "channel_title", "string"),
        ("category_id", "string", "category_id", "bigint"),
        ("publish_time", "string", "publish_time", "string"),
        ("tags", "string", "tags", "string"),
        ("views", "string", "views", "bigint"),
        ("likes", "string", "likes", "bigint"),
        ("dislikes", "string", "dislikes", "bigint"),
        ("comment_count", "string", "comment_count", "bigint"),
        ("thumbnail_link", "string", "thumbnail_link", "string"),
        ("comments_disabled", "string", "comments_disabled", "boolean"),
        ("ratings_disabled", "string", "ratings_disabled", "boolean"),
        ("video_error_or_removed", "string", "video_error_or_removed", "boolean"),
        ("description", "string", "description", "string"),
        ("region", "string", "region", "string"),
    ],
    transformation_ctx="clean_videos",
)

glue_context.write_dynamic_frame.from_options(
    frame=clean_videos,
    connection_type="s3",
    format="glueparquet",
    connection_options={"path": cleaned_path, "partitionKeys": ["region"]},
    format_options={"compression": "snappy"},
    transformation_ctx="write_clean_videos",
)

job.commit()
