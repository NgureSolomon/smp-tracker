# Import pytest to manage test fixtures
import pytest

import pytest


# Import TestClient to test FastAPI endpoints without running a server
from fastapi.testclient import TestClient

# Import the application module so we can replace its storage locations
from app import main

# Create a test client for sending requests to the application
client = TestClient(main.app)

# Create temporary storage locations for automated tests
@pytest.fixture
def test_csv(tmp_path, monkeypatch):

    # Define a temporary CSV file for storing test check-ins
    test_file = tmp_path / "test_checkins.csv"

    # Create a temporary directory for exported reports
    test_reports = tmp_path / "test_reports"
    test_reports.mkdir()

    # Redirect the application's CSV storage to the temporary file
    monkeypatch.setattr(main, "CSV_FILE", test_file)

    # Redirect report exports to the temporary reports directory
    monkeypatch.setattr(main, "REPORTS_DIR", test_reports)

    # Return the temporary CSV file path
    return test_file

# Check whether the application's home endpoint is working
def test_root_endpoint():

    # Send a GET request to the home endpoint
    response = client.get("/")

    # Confirm that the endpoint responds successfully
    assert response.status_code == 200
# Check whether the API rejects invalid daily check-in data
def test_invalid_checkin():

    # Submit a check-in with sleep hours above the allowed limit
    response = client.post(
        "/DailyCheckIn",
        json={
            "sleep_hours": 30,
            "water_intake": 5,
            "steps": 8000
        }
    )

    # Confirm that the API rejects the invalid input
    assert response.status_code == 422

# Check whether the API rejects negative performance values
def test_negative_checkin_values():

    # Submit a check-in containing a negative sleep value
    response = client.post(
        "/DailyCheckIn",
        json={
            "sleep_hours": -2,
            "water_intake": 5,
            "steps": 8000
        }
    )

    # Confirm that the API rejects the negative value
    assert response.status_code == 422

# Check whether the API accepts valid daily check-in data
def  test_valid_checkin(test_csv):

    # Submit a check-in containing valid performance values
    response = client.post(
        "/DailyCheckIn",
        json={
            "sleep_hours": 8,
            "water_intake": 6,
            "steps": 9000
        }
    )

    # Confirm that the check-in was successfully accepted
    assert response.status_code == 200

    # Confirm that the response contains the submitted values
    assert response.json()["data"]["steps"] == 9000

# Check whether the coaching endpoint generates recommendations
def test_coaching_endpoint():

    # Submit performance data to the coaching endpoint
    response = client.post(
        "/coaching",
        json={
            "sleep_hours": 5,
            "water_intake": 2,
            "steps": 4000
        }
    )

    # Confirm that the coaching endpoint responds successfully
    assert response.status_code == 200

    # Get the coaching recommendations from the response
    coaching = response.json()["data"]

    # Confirm that all expected coaching messages are returned
    assert "sleep_feedback" in coaching
    assert "water_feedback" in coaching
    assert "activity_feedback" in coaching
    assert "overall_message" in coaching

# Check whether the weekly summary endpoint returns a valid response
def test_weekly_summary(test_csv):

    # Request the current week's performance summary
    response = client.get("/weeklySummary")

    # Confirm that the endpoint responds successfully
    assert response.status_code == 200

    # Get the response data
    result = response.json()

    # Confirm that the response contains the expected message
    assert "message" in result

    # Confirm that the response contains the report data
    assert "data" in result
# Check whether the weekly JSON report export endpoint works

# Check whether the weekly JSON report export endpoint works
def test_weekly_report_export(test_csv):

    # Create a valid check-in using the API
    checkin_response = client.post(
        "/DailyCheckIn",
        json={
            "sleep_hours": 8,
            "water_intake": 6,
            "steps": 12000
        }
    )

    # Confirm that the check-in was successfully saved
    assert checkin_response.status_code == 200

    # Request the weekly report as a downloadable JSON file
    response = client.get("/exportWeeklyReport")

    # Confirm that the endpoint responds successfully
    assert response.status_code == 200

    # Confirm that the response contains JSON data
    assert response.headers["content-type"] == "application/json"

    # Confirm that the response contains the weekly report filename
    assert "weekly_report_" in response.headers["content-disposition"]
