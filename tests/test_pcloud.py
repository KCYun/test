import json
import os
import unittest
from io import BytesIO
from unittest.mock import patch

from self_funding.pcloud import PCloudClient, PCloudError, normalize_user_info


class FakeResponse(BytesIO):
    def __enter__(self):
        return self

    def __exit__(self, *args):
        self.close()


class PCloudTests(unittest.TestCase):
    def test_us_endpoint_and_auth_header(self):
        client = PCloudClient(token="test-token", region="us")
        response = FakeResponse(json.dumps({"result": 0, "userinfo": {"userid": 1}}).encode())
        with patch("self_funding.pcloud.urllib.request.urlopen", return_value=response) as mocked:
            self.assertEqual(client.user_info()["userinfo"]["userid"], 1)
        request = mocked.call_args.args[0]
        self.assertEqual(request.full_url, "https://api.pcloud.com/userinfo")
        self.assertEqual(request.get_header("Authorization"), "Bearer test-token")

    def test_normalize_top_level_userinfo_fields(self):
        info = normalize_user_info({"result": 0, "userid": 283612, "premium": True})
        self.assertEqual(info["userid"], 283612)
        self.assertIs(info["premium"], True)

    def test_normalize_legacy_nested_userinfo_fields(self):
        info = normalize_user_info({"result": 0, "userinfo": {"userid": 123, "premium": False}})
        self.assertEqual(info["userid"], 123)
        self.assertIs(info["premium"], False)

    def test_defaults_to_eu_endpoint(self):
        client = PCloudClient(token="test-token")
        self.assertEqual(client.region, "eu")
        self.assertEqual(client.base_url, "https://eapi.pcloud.com")

    def test_rejects_unknown_region(self):
        with self.assertRaises(PCloudError):
            PCloudClient(token="x", region="ap")

    def test_api_error_does_not_leak_token(self):
        client = PCloudClient(token="secret-token", region="us")
        response = FakeResponse(json.dumps({"result": 1000}).encode())
        with patch("self_funding.pcloud.urllib.request.urlopen", return_value=response):
            with self.assertRaises(PCloudError) as caught:
                client.user_info()
        self.assertNotIn("secret-token", str(caught.exception))


if __name__ == "__main__":
    unittest.main()
