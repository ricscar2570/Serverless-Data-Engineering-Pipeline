from pyspark.sql.functions import lit
import os
bucket = os.getenv("ENERGY_BUCKET", "data-lake-serverless")
from pyspark.context import SparkContext
from awsglue.context import GlueContext

glueContext = GlueContext(SparkContext.getOrCreate())
spark = glueContext.spark_session

data_frame = glueContext.create_dynamic_frame.from_options(
    connection_type="s3",
    connection_options={"paths": [f"s3://{bucket}/raw-data/"]},
    format="json"
)

transformed_data = data_frame.toDF().withColumn("processed", lit(True))
transformed_data.write.mode("overwrite").json(f"s3://{bucket}/processed-data/")
