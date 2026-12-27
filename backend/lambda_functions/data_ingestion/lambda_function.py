"""Package with energy_contract.py. Conditional PUT preserves the first event."""
import json
import os
if __package__:
    from .energy_contract import key, normalize
else:
    from energy_contract import key, normalize


def lambda_handler(event, context, s3=None):
    try:
        data = json.loads(event["body"])
        row = normalize(data)
    except (ValueError, KeyError, TypeError):
        return {"statusCode": 400, "body": "Errore di validazione"}
    if s3 is None:
        import boto3
        s3 = boto3.client("s3")
    location = dict(Bucket=os.getenv("ENERGY_BUCKET", "data-lake-serverless"), Key=key(row))
    # Preserve the device, value and timestamp columns expected by Glue.
    body = {**data, **row}
    try:
        s3.put_object(**location, Body=json.dumps(body).encode(), IfNoneMatch="*")
    except Exception as exc:
        if getattr(exc, "response", {}).get("Error", {}).get("Code") != "PreconditionFailed":
            raise
        prior = json.loads(s3.get_object(**location)["Body"].read())
        if normalize(prior) != row:
            return {"statusCode": 409, "body": "Conflicting event ID"}
    return {"statusCode": 200, "body": "Successo"}
