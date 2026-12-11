# ATC Flight Strip Console: Selenium test suite

CSC418 DevOps for Cloud Computing, Assignment 3 (Huzaima Imtiaz, FA23-BDS-017).

20 automated Selenium tests (Python, pytest, headless Chrome) for the
[ATC Flight Strip Console](https://github.com/huzaimaimtiaz/atc-flight-strip-console),
a PHP web app backed by a MySQL database server.

## Run with Docker (as the Jenkins pipeline does)

```bash
docker build -t atc-selenium-tests .
docker run --rm --network atc-a3-net --shm-size=1g \
  -e BASE_URL=http://web -v "$PWD/results:/results" atc-selenium-tests
```

The container writes `junit.xml`, `report.html` and one screenshot per test to `/results`.

## Tests

| # | Test |
|---|------|
| 01 | Login page loads with the console title |
| 02 | Login form has controller ID, password and sign-in button |
| 03 | Both login fields are required |
| 04 | Login page shows the database is connected |
| 05 | Wrong password is rejected |
| 06 | Unknown controller ID is rejected |
| 07 | SQL injection in the login form is rejected |
| 08 | Valid login opens the strip board |
| 09 | Second seeded controller can sign in |
| 10 | Strip board requires a sign-in |
| 11 | Seeded flight strips are listed |
| 12 | Board count matches the rows shown |
| 13 | Status dropdown offers all six statuses |
| 14 | Filing a new strip saves it to the database |
| 15 | A filed strip persists across sessions |
| 16 | Callsign and airports are uppercased |
| 17 | Server rejects a strip with missing fields |
| 18 | Non-numeric flight level is rejected |
| 19 | Script input is escaped, not run |
| 20 | Sign out ends the session |
