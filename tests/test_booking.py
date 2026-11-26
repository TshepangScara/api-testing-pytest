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
