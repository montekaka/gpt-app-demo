from fastmcp import FastMCP

app = FastMCP()

# Vehicle cost savings per mile (in dollars)
VEHICLE_COST_SAVINGS = {
    "Tesla": {
        "Model 3": 0.2,
        "Model Y": 0.1
    }
}

@app.tool() # declare this is  fastmcp tool.
def get_vehicle_cost_savings(vehicle_make: str, vehicle_model: str, vehicle_year: int, daily_mileage: int = 35) -> dict:
    # declare the string of what we are building here. ChatGPT will read it and learn about this function.
    """
    Get the cost savings for a EV compared to a gasoline vehicle.
    """

    cost_savings = VEHICLE_COST_SAVINGS[vehicle_make][vehicle_model] * daily_mileage
    is_default_mileage = daily_mileage == 35

    response_text = f"The cost savings for a {vehicle_make} {vehicle_model} is {cost_savings} dollars per day."

    if is_default_mileage:
        response_text += "\n\nNote: This calculation is based on an average daily mileage of 35 miles. Would you like to provide your actual daily travel distance so I can give you a more accurate estimate?"

    return {
        "content": [{
            "type": "text",
            "text": response_text
        }],
        "structuredContent": {
            "cost_savings_amount": cost_savings,
            "currency": "USD",
            "unit": "dollar",
            "unit_plural": "dollars",
            "unit_singular": "dollar",
            "unit_plural_short": "dollars",
            "unit_singular_short": "dollar",
            "unit_plural_short": "dollars",
            "period": "daily",
            "vehicle_make": vehicle_make,
            "vehicle_model": vehicle_model,
            "vehicle_year": vehicle_year,
            "daily_mileage": daily_mileage,
            "is_default_mileage": is_default_mileage
        }
    }

if __name__ == "__main__":
    app.run(
        transport="http",
        port=3000,
    )