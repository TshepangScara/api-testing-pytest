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

def test_update_booking_changes_all_fields(base_url, json_headers, booking_payload, token):
    # Given: a booking created via POST
    create_response = requests.post(f"{base_url}/booking", json=booking_payload, headers=json_headers)
    assert create_response.status_code == 200
    booking_id = create_response.json()["bookingid"]

    # When: PUT /booking/{id} with an updated payload and Cookie: token=...
    updated_payload = {
        "firstname": "Jane",
        "lastname": "Smith",
        "totalprice": 200,
        "depositpaid": False,
        "bookingdates": {
            "checkin": "2023-02-01",
            "checkout": "2023-02-05"
        },
        "additionalneeds": "Late checkout"
    }
    response = requests.put(
        f"{base_url}/booking/{booking_id}",
        json=updated_payload,
        headers={**json_headers, "Cookie": f"token={token}"},
    )

    # Then: status 200, response equals the updated payload
    assert response.status_code == 200
    assert response.json() == updated_payload

    # And: a fresh GET also equals the updated payload (it was really saved)
    get_response = requests.get(f"{base_url}/booking/{booking_id}", headers=json_headers)
    assert get_response.status_code == 200
    assert get_response.json() == updated_payload


def test_update_without_token_is_forbidden(base_url, json_headers, booking_payload):
    # Given: a booking created via POST
    create_response = requests.post(f"{base_url}/booking", json=booking_payload, headers=json_headers)
    assert create_response.status_code == 200
    booking_id = create_response.json()["bookingid"]

    # When: PUT a changed booking with NO Cookie header
    updated = {**booking_payload, "firstname": "Hacker"}
    response = requests.put(f"{base_url}/booking/{booking_id}", json=updated, headers=json_headers)

    # Then: status 403
    assert response.status_code == 403

    # And: a fresh GET still returns the original payload (it was not changed)
    get_response = requests.get(f"{base_url}/booking/{booking_id}", headers=json_headers)
    assert get_response.status_code == 200
    assert get_response.json() == booking_payload


def test_patch_booking_changes_only_sent_fields(base_url, json_headers, booking_payload, token):
    # Given: a created booking
    create_response = requests.post(f"{base_url}/booking", json=booking_payload, headers=json_headers)
    assert create_response.status_code == 200
    booking_id = create_response.json()["bookingid"]

    # When: PATCH {"firstname": "James", "totalprice": 200} with the token cookie
    patch = {"firstname": "James", "totalprice": 200}
    response = requests.patch(
        f"{base_url}/booking/{booking_id}",
        json=patch,
        headers={**json_headers, "Cookie": f"token={token}"},
    )

    # Then: 200, and the response equals booking_payload with only those 2 fields changed
    assert response.status_code == 200
    assert response.json() == {**booking_payload, **patch}


def test_delete_booking_removes_it(base_url, json_headers, booking_payload, token):
    # Given: a created booking
    create_response = requests.post(f"{base_url}/booking", json=booking_payload, headers=json_headers)
    assert create_response.status_code == 200
    booking_id = create_response.json()["bookingid"]

    # When: DELETE with the token cookie
    response = requests.delete(f"{base_url}/booking/{booking_id}", headers={"Cookie": f"token={token}"})
    assert response.ok

    # Then: a GET for that ID returns 404
    get_response = requests.get(f"{base_url}/booking/{booking_id}", headers=json_headers)
    assert get_response.status_code == 404


@pytest.mark.xfail(strict=True, raises=AssertionError,
                   reason="BUG: DELETE returns 201 Created instead of 204/200")
def test_delete_returns_204_or_200(base_url, json_headers, booking_payload, token):
    # Given: a created booking
    create_response = requests.post(f"{base_url}/booking", json=booking_payload, headers=json_headers)
    assert create_response.status_code == 2099
    booking_id = create_response.json()["bookingid"]

    # When: DELETE with the token cookie
    response = requests.delete(f"{base_url}/booking/{booking_id}", headers={"Cookie": f"token={token}"})

    # Then: status should be 204 or 200
    assert response.status_code in (204, 200)
