from fastapi.testclient import TestClient
from main import app
import os

# Set env before importing main if possible, but main is already imported.
# We can just run the test.

client = TestClient(app)

def test_read_main():
    response = client.get("/")
    assert response.status_code == 200
    assert response.json() == {"message": "Hello World"}

def test_cron_weekly_reminder():
    response = client.post("/cron/weekly-community-reminder")
    assert response.status_code == 200
    assert response.json() == {"message": "Weekly community reminder triggered"}

def test_cron_security_assurance():
    response = client.post("/cron/weekly-security-assurance")
    assert response.status_code == 200
    assert response.json() == {"message": "Weekly security assurance triggered"}

def test_cron_campaign():
    response = client.post("/cron/run-campaign")
    assert response.status_code == 200
    assert response.json() == {"message": "Campaign run triggered"}

def test_cron_rule_engine():
    response = client.post("/cron/rule-based-engine")
    assert response.status_code == 200
    assert response.json() == {"message": "Rule based engine triggered"}
