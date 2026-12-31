"""Focused tests for the Native account and appliance contracts."""

import unittest
from unittest.mock import Mock, patch

from urbancompany_native import Appliance, UrbanCompanyAuthError, UrbanCompanyClient, UrbanCompanyError
from urbancompany_native.client import media_url
from urbancompany_native.parsing import lock_history, lock_summary, purifier_details


def widget(text=None):
    return {"data": {"text": text} if text is not None else {}}


def activity(title, activity_id=None, image=None):
    return {"items": [{"data": {
        "adsTextStack": {"items": [widget(title), widget("7:40 PM • Today")]},
        "mediaContent": {"props": {"image": {"remoteSrcExternal": {"url": image}}}},
        "tapAction": {"data": {"params": {"lockActivityId": activity_id}}},
    }}]}


def store(data):
    return {"success": {"data": {"dataStore": data}}}


class ClientTests(unittest.TestCase):
    def test_discovery_scopes_devices_to_account_fields(self):
        cards = []
        for model, key in (("SMART_LOCK_GEN3", "userId"), ("RO_NATIVE_M2_UC", "customerId")):
            cards.append({"data": {"items": [{"data": {
                "tapAction": {"data": {"params": {
                    key: "test-account", "applianceId": f"{model}-test", "applianceType": model,
                }}},
                "text": model,
            }}]}})
        cards.append({"data": {"items": [{"data": {
            "tapAction": {"data": {"params": {
                "userId": "test-account", "applianceId": "other-test", "applianceType": "OTHER",
            }}},
        }}]}})
        client = UrbanCompanyClient("test-session")
        self.assertEqual(len(client.device_id), 16)
        with patch.object(client, "_post", return_value=store({"deviceCardID": {"items": cards}})):
            devices = client.discover()
        self.assertEqual([d.kind for d in devices], ["lock", "ro"])
        self.assertTrue(all(d.account_id == "test-account" for d in devices))

    def test_otp_request_and_login_do_not_use_a_shared_key(self):
        client = UrbanCompanyClient()
        reply = Mock(status_code=200)
        reply.json.side_effect = [{"success": True}, {"data": {"user": {"token": "test-session"}}}]
        with patch("urbancompany_native.client.requests.post", return_value=reply) as post:
            client.request_otp("+91 90000 00000")
            token = client.login_with_otp("+91 90000 00000", "012345")
        self.assertEqual(token, "test-session")
        otp_request, login_request = [call.kwargs for call in post.call_args_list]
        for request in (otp_request, login_request):
            self.assertEqual(request["json"]["device_id"], client.device_id)
            self.assertEqual(request["json"]["version_name"], "7.6.98")
            self.assertEqual(request["json"]["version_code"], "737")
            self.assertEqual(request["json"]["country_id"], "IND")
            self.assertEqual(request["json"]["phone"], {
                "isd_code": "+91", "phone_wo_isd": "9000000000",
            })
            self.assertEqual(request["json"]["device"]["android_id"], client.device_id)
            self.assertEqual(request["json"]["device_type"], "android")
            self.assertNotIn("X-client-key", request["headers"])
            self.assertNotIn("Authorization", request["headers"])
            self.assertFalse(request["allow_redirects"])
        self.assertEqual(otp_request["json"]["source"], "phone")
        self.assertEqual(otp_request["json"]["user_name_obj"], {"resend": False})
        self.assertNotIn("otp", otp_request["json"])
        self.assertEqual(login_request["json"]["otp"], "012345")
        self.assertNotIn("source", login_request["json"])

    def test_ten_digit_indian_number_uses_app_phone_object(self):
        client = UrbanCompanyClient()
        reply = Mock(status_code=200)
        reply.json.return_value = {"success": True}
        with patch("urbancompany_native.client.requests.post", return_value=reply) as post:
            client.request_otp("98765 43210")
        self.assertEqual(post.call_args.kwargs["json"]["phone"], {
            "isd_code": "+91", "phone_wo_isd": "9876543210",
        })

    def test_non_indian_phone_is_rejected_without_a_request(self):
        client = UrbanCompanyClient()
        with patch("urbancompany_native.client.requests.post") as post:
            with self.assertRaisesRegex(ValueError, "valid Indian mobile number"):
                client.request_otp("+1 202 555 0100")
        post.assert_not_called()

    def test_rate_limit_status_is_available_without_response_body(self):
        client = UrbanCompanyClient()
        response = Mock(status_code=429, text="private server response")
        with patch("urbancompany_native.client.requests.post", return_value=response):
            with self.assertRaisesRegex(UrbanCompanyError, "HTTP 429") as raised:
                client.request_otp("+91 90000 00000")
        self.assertEqual(raised.exception.status_code, 429)
        self.assertIsNotNone(raised.exception.duration_ms)
        self.assertNotIn("private server response", str(raised.exception))

    def test_server_error_type_is_sanitized_without_logging_response_body(self):
        client = UrbanCompanyClient()
        response = Mock(status_code=500, text="private server response")
        response.json.return_value = {"err_type": "OTP_SEND_FAILED / private details"}
        with patch("urbancompany_native.client.requests.post", return_value=response):
            with self.assertRaisesRegex(UrbanCompanyError, "HTTP 500") as raised:
                client.request_otp("+91 90000 00000")
        self.assertEqual(
            raised.exception.server_error_type, "OTP_SEND_FAILEDprivatedetails",
        )
        self.assertNotIn("private server response", str(raised.exception))

    def test_rejected_session_errors_do_not_include_response_body(self):
        client = UrbanCompanyClient("test-session")
        response = Mock(status_code=401, text="do not repeat this response")
        with patch("urbancompany_native.client.requests.post", return_value=response):
            with self.assertRaisesRegex(
                UrbanCompanyAuthError,
                "^Urban Company rejected the account session$",
            ) as raised:
                client.discover()
        self.assertEqual(raised.exception.status_code, 401)

    def test_envelope_error_does_not_pass_as_success(self):
        client = UrbanCompanyClient("test-session")
        response = Mock(status_code=200)
        response.json.return_value = {"error": {"message": "private details"}}
        with patch("urbancompany_native.client.requests.post", return_value=response):
            with self.assertRaisesRegex(UrbanCompanyError, "^Urban Company rejected the request$"):
                client.discover()

    def test_media_is_restricted_to_the_signed_cdn(self):
        valid = "https://content.urbancompany.com/example.jpg?signature=test"
        self.assertEqual(media_url(valid), valid)
        for value in (
            "http://content.urbancompany.com/example.jpg",
            "https://content.urbancompany.com.example.invalid/example.jpg",
            "https://content.urbancompany.com@127.0.0.1/example.jpg",
        ):
            self.assertIsNone(media_url(value))

    def test_preset_rejects_an_unsupported_volume_before_contacting_cloud(self):
        client = UrbanCompanyClient("test-session")
        purifier = Appliance("test-ro", "RO_NATIVE_M2_UC", "ro", "Purifier", "test-account")
        with patch.object(client, "_post") as post:
            with self.assertRaises(ValueError):
                client.set_purifier_preset(purifier, "glass", 3500)
        post.assert_not_called()


class ParsingTests(unittest.TestCase):
    def test_doorbells_use_activity_ids_and_keep_server_index_order(self):
        stamp = 1796570000
        first = f"{stamp:08x}{'0' * 15}1"
        second = f"{stamp + 7:08x}{'0' * 15}2"
        result = lock_history({
            "activity_1_0_2": activity("Door Bell Rung", first),
            "activity_divider_1_0_1": activity("Doorbell divider"),
            "activity_1_0_0": activity(
                "Doorbell Rung", second,
                f"https://content.urbancompany.com/camera_{(stamp + 7)*1000 + 240}_thumb.jpg",
            ),
        })
        self.assertEqual([row["id"] for row in result], [second, first])
        self.assertEqual([row["occurred_at"] for row in result], [stamp + 7.24, stamp])
        self.assertTrue(all(row["is_ring"] for row in result))

    def test_recorded_doorbell_unlock_precedes_an_older_fingerprint_entry(self):
        history = [
            {"title": "Door bell rung", "detail": "8:25 PM", "is_ring": True},
            {"title": "Door bell rung", "detail": "8:24 PM • Unlocked by Test Member", "is_ring": True},
            {"title": "Unlocked by Another Member", "detail": "Yesterday • Via Fingerprint", "is_ring": False},
        ]
        result = lock_summary({}, history)
        self.assertEqual(result["last_unlocked_by"], "Test Member")
        self.assertEqual(result["last_unlock_time"], "8:24 PM")
        self.assertEqual(result["last_unlock_method"], "Doorbell")

    def test_time_of_day_text_alone_has_no_absolute_event_time(self):
        result = lock_history({"activity_1_0_0": activity("Doorbell Rung")})
        self.assertIsNone(result[0]["id"])
        self.assertIsNone(result[0]["occurred_at"])

    def test_purifier_grid_preserves_label_positions_and_zero(self):
        def group(*items):
            return {"data": {"items": list(items)}}

        data = purifier_details({"applianceDetailsGrid": {"items": [
            {"items": [{}, group(widget(), widget("Healthy"), widget("12 months"))]},
            {"items": [{}, group(widget(), widget("4.5 ltr."), widget("Today"))]},
            {"items": [{}, {}, group(widget("0 L"), widget("Today"))]},
        ]}})
        self.assertEqual(data["filter_health"], "Healthy")
        self.assertEqual(data["filter_life_percentage"], 50)
        self.assertEqual(data["water_tank_liters"], 4.5)
        self.assertEqual(data["water_tank_percentage"], 56.2)
        self.assertEqual(data["daily_usage_liters"], 0)
        self.assertNotIn("output_tds", data)


if __name__ == "__main__":
    unittest.main()
