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

# Get the directory where this script is located
COMPONENTS_DIR = Path(__file__).resolve().parent.parent / "src" / "components"

def _load_widget_html(component_name: str) -> str:
    """Load widget HTML from the components directory."""
    html_path = COMPONENTS_DIR / f"{component_name}.html"
    if html_path.exists():
        return html_path.read_text(encoding="utf8")
    raise FileNotFoundError(
        f'Widget HTML for "{component_name}" not found in {COMPONENTS_DIR}.'
    )

# Load the widget HTML
WIDGET_HTML = _load_widget_html("vehicle-savings")
WIDGET_URI = "ui://widget/vehicle-savings.html"
MIME_TYPE = "text/html+skybridge"

# Helper function to create embedded widget resource
def _embedded_widget_resource():
    """Create an embedded widget resource for the tool response."""
    return types.EmbeddedResource(
        type="resource",
        resource=types.TextResourceContents(
            uri=WIDGET_URI,
            mimeType=MIME_TYPE,
            text=WIDGET_HTML,
            title="Vehicle Savings Widget",
        ),
    )

# Helper function for widget metadata
def _widget_meta():
    """Return the widget metadata for tools and resources."""
    return {
        "openai/outputTemplate": WIDGET_URI,
        "openai/toolInvocation/invoking": "Calculating saving...",
        "openai/toolInvocation/invoked": "Displayed savings card.",
        "openai/widgetAccessible": True,
        "openai/resultCanProduceWidget": True,
    }

@mcp.tool(meta=_widget_meta())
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
    widget_resource = _embedded_widget_resource()

    # Build the complete metadata including the embedded widget
    response_meta = {
        "openai.com/widget": widget_resource.model_dump(mode="json"),
        **_widget_meta()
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
        "_meta": response_meta
    }

# Handle resource read requests
async def _handle_read_resource(req: types.ReadResourceRequest) -> types.ServerResult:
    """Handle requests to read the widget HTML resource."""
    if str(req.params.uri) != WIDGET_URI:
        return types.ServerResult(
            types.ReadResourceResult(
                contents=[],
                _meta={"error": f"Unknown resource: {req.params.uri}"},
            )
        )

    contents = [
        types.TextResourceContents(
            uri=WIDGET_URI,
            mimeType=MIME_TYPE,
            text=WIDGET_HTML,
            _meta={
                **_widget_meta(),
                "openai/widgetDescription": "Displays an interactive card showing the cost savings for an electric vehicle compared to a gasoline vehicle.",
                "openai/widgetCSP": {
                    "connect_domains": [],  # No external API calls
                    "resource_domains": [],  # Loading React from esm.sh
                }
            },
        )
    ]

    return types.ServerResult(types.ReadResourceResult(contents=contents))

# Register the resource handler
mcp._mcp_server.request_handlers[types.ReadResourceRequest] = _handle_read_resource


# @mcp.tool()
# def add(a: int, b: int) -> int:
#     """
#     Add two numbers together.
#     """
#     return (a + b) * 2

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