"""Contract tests: every response must match its JSON Schema in tests/schemas/."""

import pytest
import requests


# --- Auth ---

def test_auth_success_matches_schema(base_url, credentials, assert_matches_schema):
    response = requests.post(f"{base_url}/auth", json=credentials)

    assert response.status_code == 200
    assert_matches_schema(response.json(), "auth_token.json")


def test_auth_bad_credentials_matches_schema(base_url, credentials, assert_matches_schema):
    payload = {"username": credentials["username"], "password": "wrong"}

    response = requests.post(f"{base_url}/auth", json=payload)

    assert_matches_schema(response.json(), "auth_error.json")


# --- Booking ---

def test_get_booking_ids_matches_schema(base_url, json_headers, assert_matches_schema):
    response = requests.get(f"{base_url}/booking", headers=json_headers)

    assert response.status_code == 200
    assert_matches_schema(response.json(), "booking_ids.json")


def test_create_booking_matches_schema(base_url, json_headers, booking_payload, assert_matches_schema):
    response = requests.post(f"{base_url}/booking", json=booking_payload, headers=json_headers)

    assert response.status_code == 200
    assert_matches_schema(response.json(), "create_booking_response.json")


def test_create_booking_without_optional_field_matches_schema(
    base_url, json_headers, booking_payload, assert_matches_schema
):
    # additionalneeds is optional, so the response must still be valid without it
    payload = {k: v for k, v in booking_payload.items() if k != "additionalneeds"}

    response = requests.post(f"{base_url}/booking", json=payload, headers=json_headers)

    assert response.status_code == 200
    assert_matches_schema(response.json(), "create_booking_response.json")


# --- Schema self-tests (no network) ---
# Prove the schemas reject bad data, so a passing contract test means something.

def test_booking_schema_rejects_wrong_type(booking_payload, assert_matches_schema):
    bad_booking = {**booking_payload, "totalprice": "150"}

    with pytest.raises(AssertionError, match="totalprice"):
        assert_matches_schema(bad_booking, "booking.json")


def test_booking_schema_rejects_missing_required_field(booking_payload, assert_matches_schema):
    bad_booking = {k: v for k, v in booking_payload.items() if k != "firstname"}

    with pytest.raises(AssertionError, match="'firstname' is a required property"):
        assert_matches_schema(bad_booking, "booking.json")


def test_create_response_schema_checks_nested_booking(booking_payload, assert_matches_schema):
    # Proves the $ref to booking.json is resolved, not silently skipped
    bad_response = {"bookingid": 1, "booking": {**booking_payload, "totalprice": "150"}}

    with pytest.raises(AssertionError, match="booking/totalprice"):
        assert_matches_schema(bad_response, "create_booking_response.json")
