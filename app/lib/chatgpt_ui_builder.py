from pathlib import Path
import mcp.types as types

# WIDGET_HTML = _load_widget_html("vehicle-savings")
# WIDGET_URI = "ui://widget/vehicle-savings.html"
# MIME_TYPE = "text/html+skybridge"


class ChatGPTUIBuilder:
    """Builder class for ChatGPT UI components."""

    COMPONENTS_DIR = Path(__file__).resolve().parent.parent.parent / "src" / "components"
    MIME_TYPE = "text/html+skybridge"

    def __init__(self, function_name: str, title: str, widget_description: str, invoking_message: str, invoked_message: str, invoked_message_plural: str):
        self.function_name = function_name
        self.html_path = self.COMPONENTS_DIR / f"{function_name}.html"
        self.widget_uri = f"ui://widget/{function_name}.html"
        self.title = title
        self.invoking_message = invoking_message
        self.invoked_message = invoked_message
        self.widget_html = self.load_widget_html()
        self.widget_description = widget_description

    def load_widget_html(self) -> str:
        """Load widget HTML from the components directory."""
        if self.html_path.exists():
            return self.html_path.read_text(encoding="utf8")
        raise FileNotFoundError(
            f'Widget HTML for "{self.function_name}" not found in {self.html_path}.'
        )

    # Helper function to create embedded widget resource
    def embedded_widget_resource(self):
        """Create an embedded widget resource for the tool response."""
        return types.EmbeddedResource(
            type="resource",
            resource=types.TextResourceContents(
                uri=self.widget_uri,
                mimeType=self.MIME_TYPE,
                text=self.widget_html,
                title=self.title, #"Vehicle Savings Widget",
            ),
        )

    # Helper function for widget metadata
    def widget_meta(self):
        """Return the widget metadata for tools and resources."""
        return {
            "openai/outputTemplate": self.widget_uri,
            "openai/toolInvocation/invoking": self.invoking_message, # "Calculating saving...",
            "openai/toolInvocation/invoked": self.invoked_message, # "Displayed savings card.",
            "openai/widgetAccessible": True,
            "openai/resultCanProduceWidget": True,
        }

    # Handle resource read requests
    async def handle_read_resource(self, req: types.ReadResourceRequest) -> types.ServerResult:
        """Handle requests to read the widget HTML resource."""
        if str(req.params.uri) != self.widget_uri:
            return types.ServerResult(
                types.ReadResourceResult(
                    contents=[],
                    _meta={"error": f"Unknown resource: {req.params.uri}"},
                )
            )

        contents = [
            types.TextResourceContents(
                uri=self.widget_uri,
                mimeType=self.MIME_TYPE,
                text=self.widget_html,
                _meta={
                    **self.widget_meta(),
                    "openai/widgetDescription": self.widget_description, # "Displays an interactive card showing the cost savings for an electric vehicle compared to a gasoline vehicle.",
                    "openai/widgetCSP": {
                        "connect_domains": [],  # No external API calls
                        "resource_domains": ["https://esm.sh"],  # Loading React from esm.sh
                    }
                },
            )
        ]

        return types.ServerResult(types.ReadResourceResult(contents=contents))