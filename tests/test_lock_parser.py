"""Tests for lock-card parsing."""

import unittest

from urban_company_web.lock_parser import parse_lock_cards


class LockParserTests(unittest.TestCase):
    """Verify extraction from the website discovery card shape."""

    def test_reads_lock_name_and_battery_from_card_description(self):
        payload = {
            "isError": False,
            "success": {
                "data": {
                    "items": [
                        {
                            "items": [
                                {
                                    "applianceId": "lock-1",
                                    "title": "Native Lock Pro",
                                    "description": "Battery: 70%",
                                    "actionData": {
                                        "type": "appliance",
                                        "data": {
                                            "applianceType": "SMART_LOCK_GEN3",
                                            "deviceType": "LOCK",
                                        },
                                    },
                                }
                            ]
                        }
                    ]
                }
            },
        }

        locks = parse_lock_cards(payload)

        self.assertEqual(len(locks), 1)
        self.assertEqual(locks[0].appliance_id, "lock-1")
        self.assertEqual(locks[0].name, "Native Lock Pro")
        self.assertEqual(locks[0].battery_percent, 70)
        self.assertEqual(locks[0].battery_description, "Battery: 70%")

    def test_ignores_other_appliances_and_deduplicates_lock_cards(self):
        card = {
            "applianceId": "lock-1",
            "title": "Native Lock Pro",
            "description": "Battery: 70%",
            "actionData": {"data": {"deviceType": "LOCK"}},
        }
        payload = {
            "success": {
                "data": {
                    "items": [
                        card,
                        card,
                        {
                            "applianceId": "lamp-1",
                            "title": "Lamp",
                            "description": "Battery: 50%",
                            "actionData": {"data": {"deviceType": "LIGHT"}},
                        },
                    ]
                }
            }
        }

        locks = parse_lock_cards(payload)

        self.assertEqual([lock.appliance_id for lock in locks], ["lock-1"])

    def test_missing_or_out_of_range_battery_is_unknown(self):
        payload = {
            "success": {
                "data": {
                    "items": [
                        {
                            "applianceId": "lock-1",
                            "title": "Front door",
                            "description": "Battery: 140%",
                            "actionData": {"data": {"deviceType": "LOCK"}},
                        }
                    ]
                }
            }
        }

        locks = parse_lock_cards(payload)

        self.assertEqual(len(locks), 1)
        self.assertIsNone(locks[0].battery_percent)

    def test_bad_payload_returns_empty_list(self):
        self.assertEqual(parse_lock_cards(None), [])
        self.assertEqual(parse_lock_cards({"success": {"data": {"items": []}}}), [])


if __name__ == "__main__":
    unittest.main()
