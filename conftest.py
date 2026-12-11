"""Shared fixtures for the ATC Flight Strip Console Selenium suite.

Every test gets a fresh headless Chrome session. BASE_URL points at the
deployment under test, for example http://web inside the Jenkins pipeline
or http://localhost:8300 when run by hand.
"""

import os
import re
import uuid

import pytest
from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait

# Results are written into a folder shared with the Jenkins agent, which runs
# as another user, so it must be able to clean them up before the next run.
os.umask(0)

BASE_URL = os.environ.get("BASE_URL", "http://localhost:8300").rstrip("/")
RESULTS_DIR = os.environ.get("RESULTS_DIR", "/results")

USERS = {
    "huzaima": {"password": "Fa23Bds017", "full_name": "Huzaima Imtiaz", "reg_no": "FA23-BDS-017"},
    "qasim": {"password": "Devops2026", "full_name": "Qasim Malik", "reg_no": "INSTRUCTOR"},
}


def _chrome_options():
    options = webdriver.ChromeOptions()
    options.add_argument("--headless=new")
    options.add_argument("--no-sandbox")
    options.add_argument("--disable-dev-shm-usage")
    options.add_argument("--disable-gpu")
    options.add_argument("--window-size=1366,900")
    binary = os.environ.get("CHROME_BIN")
    if binary:
        options.binary_location = binary
    return options


@pytest.fixture
def driver(request):
    driver_path = os.environ.get("CHROMEDRIVER_PATH")
    service = Service(driver_path) if driver_path else Service()
    browser = webdriver.Chrome(service=service, options=_chrome_options())
    browser.implicitly_wait(2)
    yield browser
    # Keep a screenshot of the final page of every test for the report.
    shots = os.path.join(RESULTS_DIR, "screenshots")
    try:
        os.makedirs(shots, exist_ok=True)
        name = re.sub(r"[^A-Za-z0-9_]+", "_", request.node.name)
        browser.save_screenshot(os.path.join(shots, f"{name}.png"))
    except OSError:
        pass
    browser.quit()


@pytest.fixture
def wait(driver):
    return WebDriverWait(driver, 15)


def url(path=""):
    return f"{BASE_URL}/{path.lstrip('/')}"


def login(driver, wait, username, password):
    driver.get(url("index.php"))
    driver.find_element(By.ID, "username").clear()
    driver.find_element(By.ID, "username").send_keys(username)
    driver.find_element(By.ID, "password").send_keys(password)
    driver.find_element(By.CSS_SELECTOR, "button[type=submit]").click()
    wait.until(lambda d: "home.php" in d.current_url or d.find_elements(By.CSS_SELECTOR, ".alert.bad"))


def unique_callsign(prefix="T"):
    return (prefix + uuid.uuid4().hex[:6]).upper()


def file_strip(driver, wait, callsign, origin="OPIS", destination="OPKC",
               aircraft="A320", level="350", status="SCHEDULED", remarks="Selenium test strip"):
    from selenium.webdriver.support.ui import Select

    driver.find_element(By.ID, "callsign").send_keys(callsign)
    driver.find_element(By.ID, "aircraft").send_keys(aircraft)
    driver.find_element(By.ID, "origin").send_keys(origin)
    driver.find_element(By.ID, "destination").send_keys(destination)
    if level:
        driver.find_element(By.ID, "level").send_keys(level)
    Select(driver.find_element(By.ID, "status")).select_by_value(status)
    driver.find_element(By.ID, "remarks").send_keys(remarks)
    submit = driver.find_element(By.CSS_SELECTOR, "form button[type=submit]")
    submit.click()
    # The board is already on home.php, so wait for the page to actually
    # reload (the old button goes stale) and for the new strip to appear.
    wait.until(EC.staleness_of(submit))
    wait.until(EC.presence_of_element_located((By.CSS_SELECTOR, "table.board tbody tr")))
    wait.until(lambda d: callsign.upper() in d.find_element(By.CSS_SELECTOR, "table.board tbody").text)
