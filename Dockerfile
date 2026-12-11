# Test runner image for the ATC Flight Strip Console Selenium suite.
#
# Based on the official Selenium image, which already ships Google Chrome,
# the matching ChromeDriver and a Python virtual environment. The suite runs
# Chrome in headless mode, so no display is needed on the EC2 server.
FROM selenium/standalone-chrome:158.0-20261124

ENV CHROME_BIN=/usr/bin/google-chrome \
    CHROMEDRIVER_PATH=/usr/bin/chromedriver \
    RESULTS_DIR=/results \
    PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

USER root
RUN mkdir -p /results /tests && chown -R seluser:seluser /results /tests
USER seluser

WORKDIR /tests
COPY --chown=seluser:seluser requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY --chown=seluser:seluser . .

# Results (JUnit XML, HTML report, screenshots) are written to /results,
# which the Jenkins pipeline mounts from its workspace.
ENTRYPOINT ["python3", "-m", "pytest", "-v", "-p", "no:cacheprovider", \
            "--junitxml=/results/junit.xml", \
            "--html=/results/report.html", "--self-contained-html"]
