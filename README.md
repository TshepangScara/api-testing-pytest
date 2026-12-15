# REST API Test Suite: Restful-Booker

[![API Tests](https://github.com/TshepangScara/api-testing-pytest/actions/workflows/api-tests.yml/badge.svg)](https://github.com/TshepangScara/api-testing-pytest/actions/workflows/api-tests.yml)

Automated API tests for [Restful-Booker](https://restful-booker.herokuapp.com/apidoc/index.html), a public practice booking API. Built with **Python, requests and pytest**.

**Status:** in progress. Health check, auth and full booking CRUD are covered (15 tests: 11 pass, 4 xfail for documented API bugs). CI runs on every push. Schema validation is next.

## Tech stack

| Area | Tools |
|---|---|
| Language | Python 3.13 (CI runs 3.12) |
| HTTP client | requests |
| Test runner | pytest |
| Config | python-dotenv (credentials from `.env`) |
| CI | GitHub Actions, with a JUnit XML report uploaded on every run |
| Manual testing | Postman collection in [`postman/`](postman/) |
| Planned | jsonschema (contract tests), pytest-html (reports) |

## Test coverage

| Area | Endpoint | What is tested |
|---|---|---|
| Health check | `GET /ping` | API is up (201 Created) |
| Authentication | `POST /auth` | Valid credentials return a non-empty token |
| Authentication | `POST /auth` | Wrong password returns no token and the reason "Bad credentials" |
| Authentication | `POST /auth` | Wrong password should return 401 (defect) |
| Fixtures | n/a | Session-scoped token is a valid string and is reused across tests |
| Create | `POST /booking` | Returns 200 and an integer `bookingid` |
| Create | `POST /booking` | No `Accept` header should return 406 (defect) |
| Create | `POST /booking` | No `Content-Type` header should return 400/415 (defect) |
| Read | `GET /booking/{id}` | Returned record equals the payload that was sent |
| Update | `PUT /booking/{id}` | With a token, every field changes and a fresh GET confirms it was saved |
| Update | `PUT /booking/{id}` | Without a token, returns 403 and the booking is unchanged |
| Partial update | `PATCH /booking/{id}` | Only the fields sent change |
| Delete | `DELETE /booking/{id}` | Booking is removed and a GET returns 404 |
| Delete | `DELETE /booking/{id}` | Should return 204 or 200 (defect) |

## Defects found

| Endpoint | Expected | Actual |
|---|---|---|
| `POST /auth` with a wrong password | `401 Unauthorized` | `200 OK` with `{"reason": "Bad credentials"}` |
| `POST /booking` with no `Accept` header | `406 Not Acceptable` | `418 I'm a Teapot` |
| `POST /booking` with no `Content-Type` header | `400` or `415` | `500 Internal Server Error` |
| `DELETE /booking/{id}` | `204 No Content` or `200 OK` | `201 Created` |

Each defect test is marked `xfail(strict=True, raises=AssertionError)`:

- `strict=True`: if the API is fixed, the test unexpectedly passes and fails the run, so the marker gets removed.
- `raises=AssertionError`: only a failed assertion counts as the known defect. A setup error (such as missing credentials) is reported as a real error, not hidden as the known bug.

## Design decisions

- **Fixtures in `conftest.py`.** `base_url`, `credentials`, `token`, `json_headers` and `booking_payload` are shared by every test, so no URL, login or payload logic is repeated.
- **Session scope for auth.** `token` is session-scoped, so the suite calls `/auth` once per run instead of once per test. Its dependencies are session-scoped too, which avoids a `ScopeMismatch`.
- **Each test creates its own booking.** Tests never depend on each other or on data already in the shared public API.
- **Verify with a fresh GET.** Update and delete tests read the booking back, so they check what was saved, not only what the response said.
- **No secrets in code.** Credentials come from a `.env` file locally and from GitHub Actions secrets in CI. If they are missing, the `credentials` fixture fails with a clear message instead of a `KeyError`.
- **Positive and negative tests.** Each endpoint is tested with valid and invalid input, asserting on status codes and JSON bodies.

## Run it locally

```powershell
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
```

Create a `.env` file in the project root (it is gitignored) with Restful-Booker's public practice credentials:

```
RB_USERNAME=admin
RB_PASSWORD=password123
```

Then run:

```powershell
pytest -v
```

Expected result: `11 passed, 4 xfailed`.

## CI

[`.github/workflows/api-tests.yml`](.github/workflows/api-tests.yml) runs the suite on every push to `main`, on pull requests and on demand. Credentials come from the `RB_USERNAME` and `RB_PASSWORD` repository secrets. The JUnit report (`report.xml`) is uploaded as a build artifact even when tests fail.

## Project structure

```
api-testing-pytest/
├── .github/workflows/
│   └── api-tests.yml     # GitHub Actions CI
├── postman/              # Postman collection and environment
├── requirements.txt
└── tests/
    ├── conftest.py       # base_url, credentials, token, headers and payload fixtures
    ├── test_health.py    # GET /ping
    ├── test_auth.py      # POST /auth, positive, negative and defect tests
    └── test_booking.py   # Booking CRUD, auth checks and defect tests
```

## Roadmap

- [x] Health check
- [x] Authentication tests and session-scoped token fixture
- [x] Booking CRUD: create, read, update (with token), partial update, delete (with token)
- [x] GitHub Actions CI with a test report
- [ ] Negative tests: invalid IDs, missing fields
- [ ] JSON Schema validation of responses
- [ ] HTML report with pytest-html
