from dotenv import load_dotenv
load_dotenv()

import json
import os
from pathlib import Path

import pytest
import requests
from jsonschema import Draft202012Validator
from referencing import Registry, Resource

SCHEMA_DIR = Path(__file__).parent / "schemas"

#fixture to provide the base URL for the API

@pytest.fixture(scope="session")
def base_url():
    return "https://restful-booker.herokuapp.com"

 #fixture to provide valid credentials for authentication tests

@pytest.fixture(scope="session")
def credentials():
    username = os.environ.get("RB_USERNAME")
    password = os.environ.get("RB_PASSWORD")

    if not username or not password:
        pytest.fail("RB_USERNAME and RB_PASSWORD missing. Add them to a .env file in the project root (see README)")

    return {"username": username, "password": password}

@pytest.fixture(scope="session")
def token(base_url, credentials):
    print("\n[LOGIN] calling /auth for a token")
    response = requests.post(f"{base_url}/auth", json=credentials)
    assert response.status_code == 200, f"Login failed: {response.text}"
    return response.json()["token"]


@pytest.fixture
def json_headers():
    return {"Accept": "application/json"}


@pytest.fixture
def booking_payload():
    return {
        "firstname": "John",
        "lastname": "Doe",
        "totalprice": 150,
        "depositpaid": True,
        "bookingdates": {
            "checkin": "2023-01-01",
            "checkout": "2023-01-10"
        },
        "additionalneeds": "Breakfast"
    }


@pytest.fixture(scope="session")
def schema_registry():
    # Load every schema in tests/schemas/ so they can $ref each other by file name
    resources = []
    for path in SCHEMA_DIR.glob("*.json"):
        schema = json.loads(path.read_text(encoding="utf-8"))
        resources.append((path.name, Resource.from_contents(schema)))
    return Registry().with_resources(resources)


@pytest.fixture(scope="session")
def assert_matches_schema(schema_registry):
    def _assert(instance, schema_name):
        schema = schema_registry.contents(schema_name)
        validator = Draft202012Validator(schema, registry=schema_registry)
        errors = sorted(validator.iter_errors(instance), key=lambda e: [str(p) for p in e.path])
        if errors:
            details = "\n".join(
                f"  {'/'.join(map(str, e.path)) or '<root>'}: {e.message}" for e in errors
            )
            # AssertionError, so it works with xfail(raises=AssertionError)
            raise AssertionError(f"Response does not match {schema_name}:\n{details}")

    return _assert
