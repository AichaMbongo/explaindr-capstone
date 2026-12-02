"""Serve the built educational UI without importing the model or database."""
from pathlib import Path
from fastapi import FastAPI, Request
from fastapi.responses import FileResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from routers.assistant_demo import router

app = FastAPI(title="ExplainDR isolated educational preview")
app.include_router(router)


@app.get('/')
def index(request: Request):
    # The isolated server has no login/database routes; keep its entry in demo mode.
    if request.query_params.get('demo') != 'assistant':
        return RedirectResponse('/?demo=assistant')
    return FileResponse(Path(__file__).resolve().parents[1] / 'frontend' / 'dist' / 'index.html')


app.mount("/", StaticFiles(directory=Path(__file__).resolve().parents[1] / "frontend" / "dist", html=True), name="frontend")
