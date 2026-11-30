import json

import pytest
import requests


def test_create_booking_returns_booking_id(base_url, json_headers, booking_payload):
    response = requests.post(f"{base_url}/booking", json=booking_payload, headers=json_headers)

    assert response.status_code == 200
    body = response.json()
    assert "bookingid" in body
    assert isinstance(body["bookingid"], int)


def test_get_booking_returns_created_booking(base_url, json_headers, booking_payload):
    # Given: a booking created via POST /booking
    create_response = requests.post(f"{base_url}/booking", json=booking_payload, headers=json_headers)
    assert create_response.status_code == 200
    booking_id = create_response.json()["bookingid"]

    # When: GET /booking/{bookingid} with Accept: application/json
    response = requests.get(f"{base_url}/booking/{booking_id}", headers=json_headers)

    # Then: status is 200
    assert response.status_code == 200

    # And: the whole record matches what you sent
    assert response.json() == booking_payload


@pytest.mark.xfail(strict=True, raises=AssertionError,
                   reason="BUG: missing Accept header returns 418 instead of 406")
def test_create_without_accept_returns_406(base_url, booking_payload):
    # Given/When: POST /booking with NO Accept header
    # (None removes it; otherwise requests sends Accept: */*)
    response = requests.post(f"{base_url}/booking", json=booking_payload, headers={"Accept": None})

    # Then: status should be 406
    assert response.status_code == 406


@pytest.mark.xfail(strict=True, raises=AssertionError,
                   reason="BUG: missing Content-Type crashes the server with 500")
def test_create_without_content_type_returns_4xx(base_url, booking_payload, json_headers):
    # Given/When: POST /booking with a JSON body but NO Content-Type
    # (data= rather than json=, which would set Content-Type automatically)
    response = requests.post(f"{base_url}/booking", data=json.dumps(booking_payload), headers=json_headers)

    assert response.status_code in (400, 415)


