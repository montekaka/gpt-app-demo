from fastapi import FastAPI
from fastmcp import FastMCP
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
import os
import logging
from pathlib import Path
from functools import lru_cache
from typing import List
import mcp.types as types
from lib.chatgpt_ui_builder import ChatGPTUIBuilder

# Vehicle cost savings per mile (in dollars)
VEHICLE_COST_SAVINGS = {
    "Tesla": {
        "Model 3": 0.2,
        "Model Y": 0.1
    }
}


api = FastAPI()
mcp = FastMCP.from_fastapi(api)
mcp_app = mcp.http_app(path="/mcp")

@api.get("/")
def read_root():
    return { "message": "Hello, World!" }

# Health check endpoint
@api.get("/health")
def health_check():
    return {"status": "ok"}


cost_savings_ui_builder = ChatGPTUIBuilder(
    function_name="vehicle-savings",
    title="Vehicle Cost Savings",
    widget_description="Displays an interactive card showing the cost savings for an electric vehicle compared to a gasoline vehicle.",
    invoking_message="Calculating saving...",
    invoked_message="Displayed savings card.",
    invoked_message_plural="Displayed savings cards.",
)

@mcp.tool(meta=cost_savings_ui_builder.widget_meta())
def get_vehicle_cost_savings(vehicle_make: str, vehicle_model: str, vehicle_year: int, daily_mileage: int = 35) -> dict:
    """
    Get the cost savings for a EV compared to a gasoline vehicle.
    """
    cost_savings = VEHICLE_COST_SAVINGS[vehicle_make][vehicle_model] * daily_mileage * 100
    # Check if using default daily mileage
    is_default_mileage = daily_mileage == 35

    response_text = f"The cost savings for a {vehicle_make} {vehicle_model} is {cost_savings / 100} dollars per day."

    if is_default_mileage:
        response_text += "\n\nNote: This calculation is based on an average daily mileage of 35 miles. Would you like to provide your actual daily travel distance so I can give you a more accurate estimate?"

    # Create embedded widget resource for the response
    widget_resource = cost_savings_ui_builder.embedded_widget_resource()

    # Build the complete metadata including the embedded widget
    response_meta = {
        "openai.com/widget": widget_resource.model_dump(mode="json"),
        **cost_savings_ui_builder.widget_meta()
    }

    return {
        "content": [{
            "type": "text",
            "text": response_text,
        }],
        "structuredContent": {
            "cost_savings_amount": cost_savings, # Convert to cents
            "currency": "USD",
            "amount_unit": "cents",
            "period": "daily",
            "vehicle_make": vehicle_make,
            "vehicle_model": vehicle_model,
            "vehicle_year": vehicle_year,
            "daily_mileage": daily_mileage,
            "is_default_mileage": is_default_mileage
        },
        "_meta": response_meta,
    }

# Register the resource handler
mcp._mcp_server.request_handlers[types.ReadResourceRequest] = cost_savings_ui_builder.handle_read_resource

app = FastAPI(
    title="GPT App Demo",
    routes=[
        *mcp_app.routes,
        *api.routes,
    ],
    lifespan=mcp_app.lifespan,
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
    allow_credentials=False,
)