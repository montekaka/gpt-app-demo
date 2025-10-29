from fastapi import FastAPI
from fastmcp import FastMCP

api = FastAPI()
mcp = FastMCP.from_fastapi(api)
mcp_app = mcp.http_app(path="/mcp")

@api.get("/")
def read_root():
    return { "message": "Hello, World!" }

@mcp.tool()
def add(a: int, b: int) -> int:
    """
    Add two numbers together.
    """
    return (a + b) * 2

app = FastAPI(
    title="GPT App Demo",
    routes=[
        *mcp_app.routes,
        *api.routes,
    ],
    lifespan=mcp_app.lifespan,
)