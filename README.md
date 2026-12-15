# REST API Test Suite: Restful-Booker

[![API Tests](https://github.com/TshepangScara/api-testing-pytest/actions/workflows/api-tests.yml/badge.svg)](https://github.com/TshepangScara/api-testing-pytest/actions/workflows/api-tests.yml)

Automated API tests for [Restful-Booker](https://restful-booker.herokuapp.com/apidoc/index.html), a public practice booking API. Built with **Python, requests and pytest**.

**Status:** in progress. Health check, auth, full booking CRUD and JSON Schema contract tests are covered (36 tests: 32 pass, 4 xfail for documented API bugs). CI runs on every push. See the [bug report](docs/BUG_REPORT.md) for the defects found.

## Tech stack

| Area | Tools |
|---|---|
| Language | Python 3.13 (CI runs 3.12) |
| HTTP client | requests |
| Test runner | pytest |
| Contract tests | jsonschema (Draft 2020-12), schemas in [`tests/schemas/`](tests/schemas/) |
| Config | python-dotenv (credentials from `.env`) |
| CI | GitHub Actions, with a JUnit XML report uploaded on every run |
| Manual testing | Postman collection in [`postman/`](postman/) |
| Planned | pytest-html (reports) |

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
| Contract | `POST /auth` (success and failure), `GET /booking`, `GET /booking/{id}`, `POST`, `PUT`, `PATCH /booking` | Response body matches its JSON Schema: required fields, types, `YYYY-MM-DD` dates, no unexpected fields |
| Contract | n/a (offline) | Schemas reject bad data (wrong types, missing fields, bad dates, extra fields) and resolve `$ref`, so a passing contract test means something |

## Defects found

Full details, steps to reproduce and evidence are in [docs/BUG_REPORT.md](docs/BUG_REPORT.md).

| Endpoint | Expected | Actual |
|---|---|---|
| `POST /auth` with a wrong password | `401 Unauthorized` | `200 OK` with `{"reason": "Bad credentials"}` |
| `POST /booking` with no `Accept` header | `200 OK` with JSON (or `406 Not Acceptable`) | `418 I'm a Teapot` |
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
- **Schemas as files, not code.** Each response shape lives in its own JSON Schema file, and `create_booking_response.json` reuses `booking.json` with `$ref`. The `assert_matches_schema` fixture lists every mismatch with its path (for example `booking/totalprice`), not just the first one.
- **Strict schemas.** `additionalProperties: false` means a new or renamed field fails the contract test instead of slipping through.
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

Expected result: `32 passed, 4 xfailed`.

## CI

[`.github/workflows/api-tests.yml`](.github/workflows/api-tests.yml) runs the suite on every push to `main`, on pull requests and on demand. Credentials come from the `RB_USERNAME` and `RB_PASSWORD` repository secrets. The JUnit report (`report.xml`) is uploaded as a build artifact even when tests fail.

## Project structure

```
api-testing-pytest/
├── .github/workflows/
│   └── api-tests.yml     # GitHub Actions CI
├── docs/
│   └── BUG_REPORT.md     # API defects with steps to reproduce
├── postman/              # Postman collection and environment
├── requirements.txt
└── tests/
    ├── conftest.py       # base_url, credentials, token, payload and schema fixtures
    ├── schemas/          # JSON Schemas for each response
    ├── test_health.py    # GET /ping
    ├── test_auth.py      # POST /auth, positive, negative and defect tests
    ├── test_booking.py   # Booking CRUD, auth checks and defect tests
    └── test_schemas.py   # JSON Schema contract tests
```

## Roadmap

- [x] Health check
- [x] Authentication tests and session-scoped token fixture
- [x] Booking CRUD: create, read, update (with token), partial update, delete (with token)
- [x] GitHub Actions CI with a test report
- [x] JSON Schema validation of responses
- [x] Bug report for the defects found
- [ ] Negative tests: invalid IDs, missing fields
- [ ] HTML report with pytest-html
