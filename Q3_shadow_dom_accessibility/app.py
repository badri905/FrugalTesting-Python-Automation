from pathlib import Path
from fastapi import FastAPI
from fastapi.responses import FileResponse

BASE = Path(__file__).parent
app = FastAPI(title="Q3 Nested Shadow DOM Testbed")


@app.get("/")
async def index():
    return FileResponse(BASE / "static" / "index.html")
