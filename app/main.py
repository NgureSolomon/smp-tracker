#FASTAPI app

from fastapi import FastAPI
from pydantic import BaseModel, Field
import csv
from pathlib import Path
import pandas as pd
from datetime import datetime
import json
from fastapi.responses import FileResponse
from app.coach import generate_coaching

app= FastAPI(
    title= "SMP Tracker API",
    description= "A daily performance tracker for the Self-Made Protocol (SMP) fitness program." \
    " Logs sleep, water intake, and step count." 
    " Predicts goal achievement using a trained Random Forest classifier and generates a coaching message. ",
    version= "1.0.0",
)

class DailyCheckIn(BaseModel):
    sleep_hours: float = Field(ge=0, le=24)
    water_intake: int = Field(ge=0, le=10)
    steps: int = Field(ge=0, le=100000)

# Location where daily check-ins will be stored
CSV_FILE = Path("data/checkins.csv")

# Define where generated weekly reports will be stored
REPORTS_DIR = Path("reports")

# Create the reports folder if it does not already exist
REPORTS_DIR.mkdir(parents=True, exist_ok=True)

# Create the data folder if it doesn't exist
CSV_FILE.parent.mkdir(parents=True, exist_ok=True)

@app.get("/")
def home():
    return{
        "message": "Welcome to SMP Tracker API",
        "status": "running"
    }

@app.post("/DailyCheckIn")
def create_checkin(checkin: DailyCheckIn):

    recorded_at = datetime.now().isoformat(timespec="seconds")

    file_exists = CSV_FILE.exists() and CSV_FILE.stat().st_size > 0

    if file_exists:
        df = pd.read_csv(CSV_FILE, keep_default_na=False)

        if "recorded_at" not in df.columns:
            df["recorded_at"] = ""
            df.to_csv(CSV_FILE, index=False)

    with open(CSV_FILE, mode="a", newline="") as file:

        writer = csv.DictWriter(
            file,
            fieldnames=[
                "sleep_hours",
                "water_intake",
                "steps",
                "recorded_at"
            ]
        )

        if not file_exists:
            writer.writeheader()

        data = checkin.model_dump()
        data["recorded_at"] = recorded_at

        writer.writerow(data)

    return {
        "message": "Daily check-in received",
        "data": data
    }

@app.get("/daily_checkins")
def get_checkins():
    if not CSV_FILE.exists():
        return{
            "message": "No check-ins found",
            "data": []
        }
   
    try:
        df = pd.read_csv(CSV_FILE, keep_default_na=False)

    except pd.errors.EmptyDataError:
        return {
            "message": "No check-ins found",
            "data": []
        }

    return {
        "total_checkins": len(df),
        "data": df.to_dict(orient="records")
    }  

   
# Generate the weekly performance report from saved check-ins
def generate_weekly_report():

    # Check whether the check-in CSV file exists
    if not CSV_FILE.exists():
        return None

    try:
        # Load saved check-ins while preserving empty cells
        df = pd.read_csv(CSV_FILE, keep_default_na=False)

    except pd.errors.EmptyDataError:
        # Return no report if the CSV has no column headings
        return None

    # Make sure the required columns are available
    required_columns = [
        "recorded_at",
        "sleep_hours",
        "water_intake",
        "steps"
    ]

    if not all(column in df.columns for column in required_columns):
        return None

    # Remove records that have missing required information
    df = df.dropna(subset=required_columns)

    # Remove records that have empty timestamps
    df = df[df["recorded_at"].astype(str).str.strip() != ""]

    if df.empty:
        return None

    # Convert recorded timestamps into datetime values
    df["recorded_at"] = pd.to_datetime(
        df["recorded_at"],
        errors="coerce"
    )

    # Remove records with invalid timestamps
    df = df.dropna(subset=["recorded_at"])

    if df.empty:
        return None

    # Convert performance values into numeric data
    for column in ["sleep_hours", "water_intake", "steps"]:
        df[column] = pd.to_numeric(df[column], errors="coerce")

    # Remove records with invalid performance values
    df = df.dropna(subset=["sleep_hours", "water_intake", "steps"])

    if df.empty:
        return None

    # Calculate the current week's date range (Monday to Sunday)
    today = pd.Timestamp.today().normalize()
    week_start = today - pd.Timedelta(days=today.weekday())
    week_end = week_start + pd.Timedelta(days=6)

    # Select only records belonging to the current week
    weekly_data = df[
        (df["recorded_at"] >= week_start) &
        (df["recorded_at"] < week_start + pd.Timedelta(days=7))
    ]

    if weekly_data.empty:
        return None

    # Calculate the percentage of check-ins that achieved the step goal
    goal_achievements = int((weekly_data["steps"] >= 10000).sum())

    goal_percentage = round(
        (weekly_data["steps"] >= 10000).mean() * 100, 2
    )

    # Return the completed weekly report as a dictionary
    return {
        "week_start": str(week_start.date()),
        "week_end": str(week_end.date()),
        "total_checkins": len(weekly_data),
        "days_with_checkins": weekly_data["recorded_at"].dt.date.nunique(),
        "average_sleep": round(weekly_data["sleep_hours"].mean(), 2),
        "average_water_intake": round(weekly_data["water_intake"].mean(), 2),
        "total_steps": int(weekly_data["steps"].sum()),
        "average_steps": round(weekly_data["steps"].mean(), 2),
        "goal_achievements": goal_achievements,
        "goal_achievement_percentage": goal_percentage
    }

@app.get("/weeklySummary")
def weekly_summary():

    # Generate the report using the shared helper function
    report = generate_weekly_report()

    # Handle situations where no weekly report can be generated
    if report is None:
        return {
            "message": "No check-ins available for this week's report",
            "data": {}
        }

    # Return the calculated weekly report
    return {
        "message": "Weekly summary generated successfully",
        "data": report
    }

@app.get("/exportWeeklyReport")
def export_weekly_report():

    # Generate the report using the shared helper function
    report = generate_weekly_report()

    # Check whether there is enough data to create a report
    if report is None:
        return {
            "message": "No weekly report available for export"
        }

    # Define the JSON report filename using the report's week start date
    report_filename = f"weekly_report_{report['week_start']}.json"

    # Create the complete file path inside the reports folder
    report_path = REPORTS_DIR / report_filename

    # Write the report dictionary into a formatted JSON file
    with open(report_path, "w", encoding="utf-8") as file:
        json.dump(report, file, indent=4)

    # Send the generated JSON file as a download
    return FileResponse(
        path=report_path,
        media_type="application/json",
        filename=report_filename
    )

@app.post("/coaching")
def get_coaching(checkin: DailyCheckIn):
    coaching= generate_coaching(
        sleep_hours= checkin.sleep_hours,
        water_intake= checkin.water_intake,
        steps= checkin.steps
    )
    return {
        "message": "Coaching feedback generated successfully",
        "data": coaching
    }