import base64
import io
import json
import unittest
from backend.lambda_functions.data_ingestion.lambda_function import lambda_handler
from backend.lambda_functions.stream_consumer.lambda_stream_consumer import lambda_handler as consume


class Exists(Exception):
    response = {"Error": {"Code": "PreconditionFailed"}}


class Store(dict):
    def put_object(self, Bucket, Key, Body, IfNoneMatch):
        assert Key.startswith("raw-data/") and IfNoneMatch == "*"
        if Key in self:
            raise Exists()
        self[Key] = Body

    def get_object(self, Bucket, Key):
        return {"Body": io.BytesIO(self[Key])}


class Adapter(unittest.TestCase):
    def test_replay_conflict(self):
        store = Store()
        def send(ts, value):
            data = dict(device_id="101", timestamp=ts, value=value)
            return lambda_handler({"body": json.dumps(data)}, None, store)["statusCode"]
        for ts in (1700000000, 1700000001, 1700000000000):
            self.assertEqual(send(ts, 42.5), 200)
        self.assertEqual(send(1700000000, 9), 409)
        self.assertEqual(send("invalid", 3), 400)
        self.assertEqual(len(store), 2)
        for body in store.values():
            self.assertEqual(json.loads(body)["wh"], 42500)

    def test_consumer(self):
        for payload in ('{"device_id":"test"}', base64.b64encode(b'{"sensor_id":"test"}').decode()):
            consume({"Records": [{"kinesis": {"data": payload}}]}, None)

    def test_storage_errors_are_retryable(self):
        from unittest.mock import patch, Mock
        import sys
        sdk = Mock()
        sdk.client.return_value.put_object.side_effect = TimeoutError()
        data = {"sensor_id": "s", "timestamp": 1704067200, "energy_consumption": 1}
        with patch.dict(sys.modules, {"boto3": sdk}), self.assertRaises(TimeoutError):
            lambda_handler({"body": json.dumps(data)}, None)
        sdk.client.assert_called_once_with("s3")
