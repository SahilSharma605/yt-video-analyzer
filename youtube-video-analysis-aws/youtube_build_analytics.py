"""AWS Glue job: join cleaned YouTube videos with category reference data."""

import sys

from awsglue.context import GlueContext
from awsglue.job import Job
from awsglue.transforms import Join
from awsglue.utils import getResolvedOptions
from pyspark.context import SparkContext

ARGS = getResolvedOptions(
    sys.argv,
    [
        "JOB_NAME",
        "CLEANED_DATABASE",
        "VIDEO_TABLE",
        "CATEGORY_TABLE",
        "ANALYTICS_BUCKET",
        "ANALYTICS_DATABASE",
        "ANALYTICS_TABLE",
    ],
)

spark_context = SparkContext()
glue_context = GlueContext(spark_context)
job = Job(glue_context)
job.init(ARGS["JOB_NAME"], ARGS)

videos = glue_context.create_dynamic_frame.from_catalog(
    database=ARGS["CLEANED_DATABASE"],
    table_name=ARGS["VIDEO_TABLE"],
    transformation_ctx="videos",
)

categories = glue_context.create_dynamic_frame.from_catalog(
    database=ARGS["CLEANED_DATABASE"],
    table_name=ARGS["CATEGORY_TABLE"],
    transformation_ctx="categories",
)

analytics_data = Join.apply(
    frame1=videos,
    frame2=categories,
    keys1=["category_id", "region"],
    keys2=["category_id", "region"],
    transformation_ctx="analytics_data",
)

sink = glue_context.getSink(
    path=f"s3://{ARGS['ANALYTICS_BUCKET']}/youtube/analytics/",
    connection_type="s3",
    updateBehavior="UPDATE_IN_DATABASE",
    partitionKeys=["region"],
    compression="snappy",
    enableUpdateCatalog=True,
    transformation_ctx="analytics_sink",
)
sink.setCatalogInfo(
    catalogDatabase=ARGS["ANALYTICS_DATABASE"],
    catalogTableName=ARGS["ANALYTICS_TABLE"],
)
sink.setFormat("glueparquet")
sink.writeFrame(analytics_data)

job.commit()
