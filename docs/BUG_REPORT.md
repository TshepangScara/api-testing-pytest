# Bug Report: Restful-Booker API

| | |
|---|---|
| **System under test** | Restful-Booker API, `https://restful-booker.herokuapp.com` ([API docs](https://restful-booker.herokuapp.com/apidoc/index.html)) |
| **Reported by** | Tshepang Molete |
| **Date** | 2026-12-15 |
| **Found with** | Automated pytest suite in this repo, confirmed by hand with `curl` |
| **Status** | Open: all 4 defects reproduced on 2026-12-15 |

## Summary

| ID | Title | Severity | Priority | Automated test |
|---|---|---|---|---|
| [BUG-001](#bug-001-failed-login-returns-200-ok-instead-of-401-unauthorized) | Failed login returns `200 OK` instead of `401 Unauthorized` | Medium | High | `test_auth.py::test_invalid_password_returns_401` |
| [BUG-002](#bug-002-create-booking-without-an-accept-header-returns-418-im-a-teapot) | Create booking without an `Accept` header returns `418 I'm a teapot` | Low | Medium | `test_booking.py::test_create_without_accept_returns_406` |
| [BUG-003](#bug-003-create-booking-without-a-content-type-header-crashes-with-500) | Create booking without a `Content-Type` header crashes with `500` | High | High | `test_booking.py::test_create_without_content_type_returns_4xx` |
| [BUG-004](#bug-004-delete-booking-returns-201-created) | Delete booking returns `201 Created` | Low | Low | `test_booking.py::test_delete_returns_204_or_200` |

**Severity** is the impact on API clients. **Priority** is how soon it should be fixed.

Each automated test is marked `xfail(strict=True)`. When a bug is fixed, its test starts passing, the run fails, and the marker must be removed. So the suite also shows when a fix ships.

---

## BUG-001: Failed login returns 200 OK instead of 401 Unauthorized

**Severity:** Medium. **Priority:** High.

**Description.** When `POST /auth` gets a wrong password, the API returns `200 OK` with a JSON body that holds a `reason`. The status code says the login worked. A client that checks only the status code treats a failed login as a success.

**Steps to reproduce**

```bash
curl -i -X POST https://restful-booker.herokuapp.com/auth \
  -H "Content-Type: application/json" \
  -d '{"username": "admin", "password": "wrong"}'
```

**Expected:** `401 Unauthorized`.

**Actual:**

```
HTTP/1.1 200 OK
Content-Type: application/json; charset=utf-8

{"reason":"Bad credentials"}
```

**Impact.** Clients have to parse the body to tell success from failure. Monitoring, gateways and retry logic that work from status codes see failed logins as successes, so brute-force attempts don't show up as auth failures.

**Suggested fix.** Return `401 Unauthorized` for bad credentials. The body can stay the same.

---

## BUG-002: Create booking without an Accept header returns 418 I'm a teapot

**Severity:** Low. **Priority:** Medium.

**Description.** `POST /booking` with a valid body and no `Accept` header returns `418 I'm a teapot`, and the booking is not created. `418` is an April Fools' status code, not a real error response.

**Steps to reproduce**

```bash
curl -i -X POST https://restful-booker.herokuapp.com/booking \
  -H "Content-Type: application/json" \
  -H "Accept:" \
  -d '{"firstname":"John","lastname":"Doe","totalprice":150,"depositpaid":true,"bookingdates":{"checkin":"2023-01-01","checkout":"2023-01-10"},"additionalneeds":"Breakfast"}'
```

(`-H "Accept:"` makes curl send no `Accept` header.)

**Expected:** `200 OK` with the JSON booking. Under RFC 9110 §12.5.1, a request with no `Accept` header accepts any media type, so the server should use its default, JSON. If the API chooses to require the header, it should return `406 Not Acceptable`.

**Actual:**

```
HTTP/1.1 418 I'm a teapot
Content-Type: text/plain; charset=utf-8

I'm a Teapot
```

**Impact.** Simple clients and scripts that don't set `Accept` can't create bookings, and the error doesn't tell them why.

**Suggested fix.** Default to `application/json` when `Accept` is missing. Use `406` only when the client asks for a type the API can't produce, such as `Accept: application/pdf`.

---

## BUG-003: Create booking without a Content-Type header crashes with 500

**Severity:** High. **Priority:** High.

**Description.** `POST /booking` with a valid JSON body but no `Content-Type` header returns `500 Internal Server Error`. A missing header is a client error, but the server fails as if it had crashed.

**Steps to reproduce**

```bash
curl -i -X POST https://restful-booker.herokuapp.com/booking \
  -H "Content-Type:" \
  -H "Accept: application/json" \
  --data-binary '{"firstname":"John","lastname":"Doe","totalprice":150,"depositpaid":true,"bookingdates":{"checkin":"2023-01-01","checkout":"2023-01-10"},"additionalneeds":"Breakfast"}'
```

**Expected:** a `4xx` client error that says what's wrong: `415 Unsupported Media Type`, or `400 Bad Request`.

**Actual:**

```
HTTP/1.1 500 Internal Server Error
Content-Type: text/plain; charset=utf-8

Internal Server Error
```

**Impact.**
- The request input isn't validated, and an unhandled error reaches the client.
- A `500` blames the server for a client mistake, which sets off false alerts and pushes clients to retry a request that will never work.
- Input that crashes the server is worth checking for wider robustness problems.

**Suggested fix.** Check `Content-Type` before parsing the body, and return `415` when it's missing or not `application/json`.

---

## BUG-004: Delete booking returns 201 Created

**Severity:** Low. **Priority:** Low.

**Description.** A successful `DELETE /booking/{id}` returns `201 Created` with the body `Created`. The booking is deleted (a later `GET` returns `404`), but the status code says a resource was created.

**Steps to reproduce**

1. Get a token:
   ```bash
   curl -X POST https://restful-booker.herokuapp.com/auth \
     -H "Content-Type: application/json" \
     -d '{"username": "admin", "password": "password123"}'
   ```
2. Create a booking with `POST /booking`, as in BUG-002 but with `Accept: application/json`, and note the `bookingid`.
3. Delete it:
   ```bash
   curl -i -X DELETE https://restful-booker.herokuapp.com/booking/<bookingid> \
     -H "Cookie: token=<token>"
   ```
4. Check that it's gone: `GET /booking/<bookingid>` returns `404`.

**Expected:** `204 No Content`, or `200 OK` with a body describing the result.

**Actual:**

```
HTTP/1.1 201 Created
Content-Type: text/plain; charset=utf-8

Created
```

**Impact.** Clients and API tools that follow HTTP semantics can misread the response, for example by looking for a `Location` header for a new resource. It also makes the API harder to trust as documentation of itself.

**Suggested fix.** Return `204 No Content` for a successful delete.

---

## Test environment

| | |
|---|---|
| API base URL | `https://restful-booker.herokuapp.com` (public instance) |
| Test client | Python 3.13, requests 2.34, pytest 9.1 (locally). Python 3.12 on `ubuntu-latest` (GitHub Actions) |
| Manual check | `curl` on Windows 11 |
| Credentials | Restful-Booker's public practice account (`admin` / `password123`) |
