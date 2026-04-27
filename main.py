from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.routes import leave_router

app = FastAPI(title="Leave Management API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"]
)

app.include_router(leave_router, prefix="/api")