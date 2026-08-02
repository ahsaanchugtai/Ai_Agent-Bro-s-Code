import sys
import asyncio

if sys.platform == "win32":
    asyncio.set_event_loop_policy(asyncio.WindowsProactorEventLoopPolicy())

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from app.routers import leads, auth

app = FastAPI(
    title="Bro's Code AI Automation Platform",
    description="AI-powered lead finding, analysis, and sales automation",
    version="0.1.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # local tool hai, isliye sab allow kar rahe hain
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(leads.router)
app.include_router(auth.router)
app.mount("/static/assets", StaticFiles(directory="static/assets"), name="assets")


@app.get("/")
async def root():
    return {"message": "Bro's Code AI Platform is running 🚀"}


@app.get("/app")
async def app_page():
    return FileResponse("static/app.html")