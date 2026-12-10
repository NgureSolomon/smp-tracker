def generate_coaching(sleep_hours, water_intake, steps):
    recommendations = []

    if sleep_hours < 7:
        recommendations.append("Aim for at least 7 hours of sleep each night.")
    elif sleep_hours > 9:
        recommendations.append("Try to limit your sleep to 9 hours or less for optimal health.")
    else:
        recommendations.append("Your sleep duration is within the recommended range.")

    if water_intake < 8:
        recommendations.append("Increase your water intake to at least 8 cups per day.")
    elif water_intake > 12:
        recommendations.append("Be cautious of excessive water intake; aim for 8-12 cups per day.")
    else:
        recommendations.append("Your water intake is within the recommended range.")

    if steps < 10000:
        recommendations.append("Try to reach at least 10,000 steps per day for better health.")
    elif steps > 20000:
        recommendations.append("Be cautious of excessive physical activity; aim for 10,000-20,000 steps per day.")
    else:
        recommendations.append("Your step count is within the recommended range.")

    return {
        "sleep_feedback": recommendations[0],
        "water_feedback": recommendations[1],
        "activity_feedback": recommendations[2],
        "overall_message": (
            "Keep building consistent habits. Small improvements every day matter."
        )
    }