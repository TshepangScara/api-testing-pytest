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


@pytest.fixture
def booking_id(base_url, json_headers, booking_payload):
    response = requests.post(f"{base_url}/booking", json=booking_payload, headers=json_headers)
    assert response.status_code == 200
    return response.json()["bookingid"]


def test_get_booking_matches_schema(base_url, json_headers, booking_id, assert_matches_schema):
    response = requests.get(f"{base_url}/booking/{booking_id}", headers=json_headers)

    assert response.status_code == 200
    assert_matches_schema(response.json(), "booking.json")


def test_update_booking_matches_schema(
    base_url, json_headers, booking_payload, booking_id, token, assert_matches_schema
):
    updated = {**booking_payload, "firstname": "Jane", "totalprice": 200}

    response = requests.put(
        f"{base_url}/booking/{booking_id}",
        json=updated,
        headers={**json_headers, "Cookie": f"token={token}"},
    )

    assert response.status_code == 200
    assert_matches_schema(response.json(), "booking.json")


def test_patch_booking_matches_schema(base_url, json_headers, booking_id, token, assert_matches_schema):
    response = requests.patch(
        f"{base_url}/booking/{booking_id}",
        json={"lastname": "Smith"},
        headers={**json_headers, "Cookie": f"token={token}"},
    )

    assert response.status_code == 200
    assert_matches_schema(response.json(), "booking.json")


# --- Schema self-tests (no network) ---
# Prove the booking schema actually rejects bad data, so a passing contract test means something.

@pytest.mark.parametrize(
    "change",
    [
        pytest.param({"totalprice": "150"}, id="totalprice-as-string"),
        pytest.param({"depositpaid": "true"}, id="depositpaid-as-string"),
        pytest.param({"firstname": None}, id="firstname-null"),
        pytest.param({"bookingdates": {"checkin": "01/01/2023", "checkout": "2023-01-10"}}, id="wrong-date-format"),
        pytest.param({"bookingdates": {"checkin": "2023-01-01"}}, id="checkout-missing"),
        pytest.param({"unexpected": "field"}, id="extra-field"),
    ],
)
def test_booking_schema_rejects_invalid_booking(booking_payload, assert_matches_schema, change):
    bad_booking = {**booking_payload, **change}

    with pytest.raises(AssertionError):
        assert_matches_schema(bad_booking, "booking.json")


@pytest.mark.parametrize("missing", ["firstname", "lastname", "totalprice", "depositpaid", "bookingdates"])
def test_booking_schema_requires_field(booking_payload, assert_matches_schema, missing):
    bad_booking = {k: v for k, v in booking_payload.items() if k != missing}

    with pytest.raises(AssertionError):
        assert_matches_schema(bad_booking, "booking.json")


def test_booking_schema_accepts_valid_payload(booking_payload, assert_matches_schema):
    assert_matches_schema(booking_payload, "booking.json")


def test_create_response_schema_checks_nested_booking(booking_payload, assert_matches_schema):
    # Proves the $ref to booking.json is resolved, not silently skipped
    bad_response = {"bookingid": 1, "booking": {**booking_payload, "totalprice": "150"}}

    with pytest.raises(AssertionError, match="booking/totalprice"):
        assert_matches_schema(bad_response, "create_booking_response.json")
