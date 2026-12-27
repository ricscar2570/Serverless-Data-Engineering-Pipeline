import base64
import json
import logging


def lambda_handler(event, context):
    for record in event["Records"]:
        data = record["kinesis"]["data"]
        # Accept the previous direct JSON test envelope as well as native Kinesis.
        raw = data if data.lstrip().startswith("{") else base64.b64decode(data, validate=True)
        payload = json.loads(raw)
        logging.info("Received reading from %s", payload.get("sensor_id", payload.get("device_id")))
