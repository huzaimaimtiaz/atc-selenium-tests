"""Selenium test suite for the ATC Flight Strip Console.

The application is a PHP web app backed by a MySQL database. These tests
drive it through headless Chrome: sign in, the strip board read from the
database, filing new strips (database writes), validation, session handling
and sign out.
"""

from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import Select

from conftest import USERS, file_strip, login, unique_callsign, url


# ---------------------------------------------------------------- sign in page

def test_01_login_page_loads(driver):
    """The sign-in page opens and shows the application title."""
    driver.get(url("index.php"))
    assert "ATC Flight Strip Console" in driver.title
    assert driver.find_element(By.TAG_NAME, "h1").text == "ATC Flight Strip Console"


def test_02_login_form_fields_present(driver):
    """The form has a controller ID box, a masked password box and a submit button."""
    driver.get(url("index.php"))
    username = driver.find_element(By.ID, "username")
    password = driver.find_element(By.ID, "password")
    button = driver.find_element(By.CSS_SELECTOR, "button[type=submit]")
    assert username.is_displayed() and password.is_displayed()
    assert password.get_attribute("type") == "password"
    assert "Sign in" in button.text


def test_03_login_fields_are_required(driver):
    """Both boxes are marked required, so an empty form is not submitted."""
    driver.get(url("index.php"))
    for field_id in ("username", "password"):
        assert driver.find_element(By.ID, field_id).get_attribute("required") is not None
    driver.find_element(By.CSS_SELECTOR, "button[type=submit]").click()
    assert "index.php" in driver.current_url
    is_valid = driver.execute_script("return document.getElementById('username').checkValidity();")
    assert is_valid is False


def test_04_database_connected_on_login_page(driver):
    """The status panel reports a live link to the MySQL database."""
    driver.get(url("index.php"))
    pill = driver.find_element(By.CSS_SELECTOR, ".meta .pill")
    assert pill.text == "CONNECTED"
    assert "atcdb" in driver.find_element(By.CSS_SELECTOR, ".meta").text


def test_05_wrong_password_is_rejected(driver, wait):
    """A known controller with the wrong password is refused."""
    login(driver, wait, "huzaima", "wrong-password")
    alert = driver.find_element(By.CSS_SELECTOR, ".alert.bad")
    assert "Access denied" in alert.text
    assert "index.php" in driver.current_url


def test_06_unknown_controller_is_rejected(driver, wait):
    """A controller ID that is not in the database is refused."""
    login(driver, wait, "ghost_controller", "Whatever123")
    assert "Access denied" in driver.find_element(By.CSS_SELECTOR, ".alert.bad").text


def test_07_sql_injection_attempt_is_rejected(driver, wait):
    """A classic SQL injection string does not get past the sign-in."""
    login(driver, wait, "' OR '1'='1", "' OR '1'='1")
    assert "Access denied" in driver.find_element(By.CSS_SELECTOR, ".alert.bad").text
    assert "home.php" not in driver.current_url


# ------------------------------------------------------------ signed-in pages

def test_08_valid_login_opens_strip_board(driver, wait):
    """The student account signs in and sees its own name and registration number."""
    user = USERS["huzaima"]
    login(driver, wait, "huzaima", user["password"])
    assert "home.php" in driver.current_url
    assert user["full_name"] in driver.find_element(By.CSS_SELECTOR, ".sub").text
    assert driver.find_element(By.CSS_SELECTOR, ".reg-plate .value").text == user["reg_no"]


def test_09_second_account_reads_its_own_record(driver, wait):
    """A different controller gets its own details from the database."""
    user = USERS["qasim"]
    login(driver, wait, "qasim", user["password"])
    assert driver.find_element(By.CSS_SELECTOR, ".reg-plate .value").text == user["reg_no"]
    assert user["full_name"] in driver.find_element(By.CSS_SELECTOR, ".sub").text


def test_10_home_requires_sign_in(driver):
    """Opening the strip board without a session sends the visitor to sign in."""
    driver.get(url("home.php"))
    assert "index.php" in driver.current_url
    assert driver.find_elements(By.ID, "username")


def test_11_seeded_strips_are_listed(driver, wait):
    """Strips seeded into MySQL appear on the board."""
    login(driver, wait, "huzaima", USERS["huzaima"]["password"])
    callsigns = [c.text for c in driver.find_elements(By.CSS_SELECTOR, "table.board td.callsign")]
    for expected in ("PK309", "EK614", "QR632"):
        assert expected in callsigns


def test_12_board_count_matches_rows(driver, wait):
    """The heading count matches the number of rows read from the database."""
    login(driver, wait, "huzaima", USERS["huzaima"]["password"])
    rows = driver.find_elements(By.CSS_SELECTOR, "table.board tbody tr")
    heading = [h.text for h in driver.find_elements(By.TAG_NAME, "h2") if "strip board" in h.text.lower()][0]
    assert f"({len(rows)})" in heading


def test_13_status_dropdown_has_all_statuses(driver, wait):
    """The status list offers the six statuses the database accepts."""
    login(driver, wait, "huzaima", USERS["huzaima"]["password"])
    options = [o.get_attribute("value") for o in Select(driver.find_element(By.ID, "status")).options]
    assert options == ["SCHEDULED", "INBOUND", "HOLDING", "CLEARED", "DEPARTED", "LANDED"]


def test_14_file_new_strip_saves_to_database(driver, wait):
    """Filing a strip writes it to MySQL and shows it at the top of the board."""
    login(driver, wait, "huzaima", USERS["huzaima"]["password"])
    callsign = unique_callsign("SEL")
    file_strip(driver, wait, callsign, status="CLEARED")
    assert "Flight strip filed to the database." in driver.find_element(By.CSS_SELECTOR, ".alert.good").text
    first_row = driver.find_element(By.CSS_SELECTOR, "table.board tbody tr")
    assert callsign in first_row.text
    assert "CLEARED" in first_row.text


def test_15_strip_persists_across_sessions(driver, wait):
    """A strip filed in one session is still there after signing out and back in."""
    login(driver, wait, "huzaima", USERS["huzaima"]["password"])
    callsign = unique_callsign("PER")
    file_strip(driver, wait, callsign)
    driver.find_element(By.LINK_TEXT, "Hand over / sign out").click()
    wait.until(EC.url_contains("index.php"))
    login(driver, wait, "qasim", USERS["qasim"]["password"])
    callsigns = [c.text for c in driver.find_elements(By.CSS_SELECTOR, "table.board td.callsign")]
    assert callsign in callsigns


def test_16_input_is_uppercased(driver, wait):
    """Lower-case callsigns and airport codes are stored in upper case."""
    login(driver, wait, "huzaima", USERS["huzaima"]["password"])
    callsign = unique_callsign("low").lower()
    file_strip(driver, wait, callsign, origin="opis", destination="oplA")
    first_row = driver.find_element(By.CSS_SELECTOR, "table.board tbody tr")
    assert callsign.upper() in first_row.text
    assert "OPIS" in first_row.text and "OPLA" in first_row.text


def test_17_server_rejects_missing_required_fields(driver, wait):
    """With browser checks removed, the server still refuses a strip with no callsign."""
    login(driver, wait, "huzaima", USERS["huzaima"]["password"])
    driver.execute_script("document.querySelector('form').setAttribute('novalidate', '');")
    driver.find_element(By.ID, "origin").send_keys("OPIS")
    driver.find_element(By.CSS_SELECTOR, "form button[type=submit]").click()
    alert = wait.until(EC.presence_of_element_located((By.CSS_SELECTOR, ".alert.bad")))
    assert "Callsign, origin and destination are required." in alert.text


def test_18_server_rejects_non_numeric_flight_level(driver, wait):
    """The server refuses a flight level that is not a number."""
    login(driver, wait, "huzaima", USERS["huzaima"]["password"])
    driver.execute_script(
        "document.querySelector('form').setAttribute('novalidate', '');"
        "document.getElementById('level').setAttribute('type', 'text');"
    )
    driver.find_element(By.ID, "callsign").send_keys(unique_callsign("BAD"))
    driver.find_element(By.ID, "origin").send_keys("OPIS")
    driver.find_element(By.ID, "destination").send_keys("OPKC")
    driver.find_element(By.ID, "level").send_keys("high")
    driver.find_element(By.CSS_SELECTOR, "form button[type=submit]").click()
    alert = wait.until(EC.presence_of_element_located((By.CSS_SELECTOR, ".alert.bad")))
    assert "Flight level must be a number" in alert.text


def test_19_script_input_is_escaped(driver, wait):
    """HTML typed into remarks is shown as text, not run as a script."""
    login(driver, wait, "huzaima", USERS["huzaima"]["password"])
    payload = "<script>window.xss=1</script>"
    file_strip(driver, wait, unique_callsign("XSS"), remarks=payload)
    remarks = driver.find_element(By.CSS_SELECTOR, "table.board tbody tr td.remarks").text
    assert payload in remarks
    assert driver.execute_script("return window.xss === undefined;")


def test_20_sign_out_ends_session(driver, wait):
    """Signing out returns to the sign-in page and the board is locked again."""
    login(driver, wait, "huzaima", USERS["huzaima"]["password"])
    driver.find_element(By.LINK_TEXT, "Hand over / sign out").click()
    wait.until(EC.url_contains("index.php"))
    driver.get(url("home.php"))
    assert "index.php" in driver.current_url
