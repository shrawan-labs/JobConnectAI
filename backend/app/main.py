
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.database import test_database_connection

from app.routers.auth import router as auth_router
from app.routers.users import router as user_router
from app.routers.jobs import router as jobs_router
from app.routers.applications import router as applications_router
from app.routers import ai

app = FastAPI(
    title="JobConnectAI",
    description="AI-Powered Job Portal API",
    version="1.0.0"
)


# CORS Configuration
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5500",
        "http://127.0.0.1:5500"
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# Register Routers
app.include_router(auth_router)
app.include_router(user_router)
app.include_router(jobs_router)
app.include_router(applications_router)
app.include_router(ai.router, prefix="/api/v1")

# Home Route
@app.get("/")
def home():
    return {
        "message": "Welcome to JobConnectAI API",
        "status": "Running"
    }


# Health Check
@app.get("/health")
def health_check():
    return {
        "status": "healthy"
    }


# Database Health Check
@app.get("/health/database")
def database_health():
    return test_database_connection()
