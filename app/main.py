
# FASTAPI APP

from fastapi import FastAPI, Depends
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session
from fastapi.responses import FileResponse

import csv
import json

from pathlib import Path
from datetime import datetime, timedelta

from app.coach import generate_coaching
from app.database import get_db
from app.models import CheckIn


app = FastAPI(
    title="SMP Tracker API",
    description=(
        "A daily performance tracker for the Self-Made Protocol (SMP) fitness program. "
        "Logs sleep, water intake, and step count. "
        "Predicts goal achievement using a trained Random Forest classifier "
        "and generates a coaching message."
    ),
    version="1.0.0",
)


# ==============================
# PYDANTIC MODEL
# ==============================

class DailyCheckIn(BaseModel):
    sleep_hours: float = Field(ge=0, le=24)
    water_intake: int = Field(ge=0, le=10)
    steps: int = Field(ge=0, le=100000)


# ==============================
# FILE LOCATIONS
# ==============================

CSV_FILE = Path("data/checkins.csv")
REPORTS_DIR = Path("reports")

# Create required directories
CSV_FILE.parent.mkdir(parents=True, exist_ok=True)
REPORTS_DIR.mkdir(parents=True, exist_ok=True)


# ==============================
# HOME ENDPOINT
# ==============================

@app.get("/")
def home():
    return {
        "message": "Welcome to SMP Tracker API",
        "status": "running"
    }


# ==============================
# DAILY CHECK-IN ENDPOINT
# ==============================

@app.post("/DailyCheckIn")
def create_checkin(
    checkin: DailyCheckIn,
    db: Session = Depends(get_db)
):

    # Convert validated data into a database record
    new_checkin = CheckIn(**checkin.model_dump())

    try:
        # Add record to database session
        db.add(new_checkin)

        # Save record permanently in PostgreSQL
        db.commit()

        # Retrieve generated ID and timestamp
        db.refresh(new_checkin)

    except Exception:
        db.rollback()
        raise

    # Prepare saved record for CSV backup
    data = {
        "id": new_checkin.id,
        "sleep_hours": float(new_checkin.sleep_hours),
        "water_intake": new_checkin.water_intake,
        "steps": new_checkin.steps,
        "recorded_at": new_checkin.recorded_at.isoformat()
    }

    # Check whether CSV file exists
    file_exists = CSV_FILE.exists()

    # Append check-in to CSV backup
    with open(
        CSV_FILE,
        mode="a",
        newline="",
        encoding="utf-8"
    ) as file:

        fieldnames = [
            "id",
            "sleep_hours",
            "water_intake",
            "steps",
            "recorded_at"
        ]

        writer = csv.DictWriter(
            file,
            fieldnames=fieldnames
        )

        # Write headings for a new or empty file
        if not file_exists or CSV_FILE.stat().st_size == 0:
            writer.writeheader()

        # Write check-in data
        writer.writerow(data)

    return {
        "message": "Daily check-in received",
        "data": data
    }


# ==============================
# RETRIEVE DAILY CHECK-INS
# ==============================

@app.get("/daily_checkins")
def get_checkins(db: Session = Depends(get_db)):

    # Retrieve all check-ins, newest first
    checkins = db.query(CheckIn).order_by(
        CheckIn.recorded_at.desc()
    ).all()

    if not checkins:
        return {
            "message": "No check-ins found",
            "data": []
        }

    # Convert database records into dictionaries
    data = [
        {
            "id": item.id,
            "sleep_hours": float(item.sleep_hours),
            "water_intake": item.water_intake,
            "steps": item.steps,
            "recorded_at": item.recorded_at.isoformat()
        }
        for item in checkins
    ]

    return {
        "message": "Check-ins retrieved successfully",
        "data": data
    }


# ==============================
# WEEKLY REPORT GENERATION
# ==============================

def generate_weekly_report(db: Session):

    today = datetime.now().date()

    # Calculate Monday and Sunday
    week_start = today - timedelta(days=today.weekday())
    week_end = week_start + timedelta(days=6)

    # Define datetime boundaries
    start_datetime = datetime.combine(
        week_start,
        datetime.min.time()
    )

    end_datetime = datetime.combine(
        week_end + timedelta(days=1),
        datetime.min.time()
    )

    # Retrieve this week's check-ins
    checkins = db.query(CheckIn).filter(
        CheckIn.recorded_at >= start_datetime,
        CheckIn.recorded_at < end_datetime
    ).all()

    if not checkins:
        return None

    # Extract performance values
    sleep_values = [
        float(item.sleep_hours) for item in checkins
    ]

    water_values = [
        item.water_intake for item in checkins
    ]

    step_values = [
        item.steps for item in checkins
    ]

    # Count distinct days with check-ins
    days_with_checkins = len({
        item.recorded_at.date() for item in checkins
    })

    # Calculate goal achievements
    goal_achievements = sum(
        steps >= 10000 for steps in step_values
    )

    goal_percentage = (
        goal_achievements / len(checkins)
    ) * 100

    return {
        "week_start": week_start.isoformat(),
        "week_end": week_end.isoformat(),
        "total_checkins": len(checkins),
        "days_with_checkins": days_with_checkins,
        "average_sleep": round(
            sum(sleep_values) / len(sleep_values), 2
        ),
        "average_water_intake": round(
            sum(water_values) / len(water_values), 2
        ),
        "total_steps": sum(step_values),
        "average_steps": round(
            sum(step_values) / len(step_values), 2
        ),
        "goal_achievements": goal_achievements,
        "goal_achievement_percentage": round(
            goal_percentage, 2
        )
    }


# ==============================
# WEEKLY SUMMARY ENDPOINT
# ==============================

@app.get("/weeklySummary")
def weekly_summary(db: Session = Depends(get_db)):

    report = generate_weekly_report(db)

    if report is None:
        return {
            "message": "No check-ins available for this week's report",
            "data": {}
        }

    return {
        "message": "Weekly summary generated successfully",
        "data": report
    }


# ==============================
# EXPORT WEEKLY REPORT
# ==============================

@app.get("/exportWeeklyReport")
def export_weekly_report(db: Session = Depends(get_db)):

    report = generate_weekly_report(db)

    if report is None:
        return {
            "message": "No weekly report available for export"
        }

    report_filename = (
        f"weekly_report_{report['week_start']}.json"
    )

    report_path = REPORTS_DIR / report_filename

    # Save report as formatted JSON
    with open(
        report_path,
        "w",
        encoding="utf-8"
    ) as file:

        json.dump(report, file, indent=4)

    # Return file for downloading
    return FileResponse(
        path=report_path,
        media_type="application/json",
        filename=report_filename
    )


# ==============================
# COACHING ENDPOINT
# ==============================

@app.post("/coaching")
def get_coaching(checkin: DailyCheckIn):

    coaching = generate_coaching(
        sleep_hours=checkin.sleep_hours,
        water_intake=checkin.water_intake,
        steps=checkin.steps
    )

    return {
        "message": "Coaching feedback generated successfully",
        "data": coaching
    }
