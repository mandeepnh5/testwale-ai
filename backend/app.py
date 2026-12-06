"""
Main entrypoint for the Genstrive backend FastAPI application.

This module initializes the FastAPI app, sets up middleware, includes all routers,
and defines the health-check root endpoint.

Routers included:
    - Authentication
    - Test generation
    - Result processing
    - Dashboard data
    - Statistics
    - Performance
    - Question management
    - Charting

CORS is enabled for all origins.
"""
from fastapi import FastAPI
from generate_test_api import router
from dashboard_data import router as dashboard_router
from db_fetch import test_db_connection
from result import router as result_router
from fastapi.middleware.cors import CORSMiddleware
from auth import authRouter
from stats_routes import stats_router
from performance import router as performance_router
from add_questions import router as questions_router
from charts import router as charts_router
from doubt_model import router as doubt_router
from upload_ppt import router as upload_router

from prometheus_fastapi_instrumentator import Instrumentator

app = FastAPI()

instrumentator = Instrumentator()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Instrument and expose metrics
instrumentator.instrument(app).expose(app)

app.include_router(authRouter, prefix="/auth")
app.include_router(router,prefix="/api")
app.include_router(result_router, prefix="/api")
app.include_router(dashboard_router, prefix="/api")
app.include_router(stats_router, prefix="/api")
app.include_router(performance_router, prefix="/api")
app.include_router(questions_router, prefix="/api")
app.include_router(charts_router, prefix="/api")
app.include_router(doubt_router,prefix="/api")
app.include_router(upload_router, prefix="/api")
@app.get("/")
def read_root():
    """
    Health check endpoint for the FastAPI application.

    Returns:
        dict: Status message indicating whether the app is running and the database connection status.
    """
    if test_db_connection():
        return {"message": "App is running. DB connected successfully."}
    else:
        return {"message": "App is running. DB connection failed."}

@app.get("/health")
def health_check():
    """
    Additional health check endpoint.
    
    Returns:
        dict: Simple health status.
    """
    return {"status": "healthy"}


if __name__ == "__main__":
    """
    Runs the FastAPI app using Uvicorn when this script is executed directly.
    """
    import uvicorn
    uvicorn.run("app:app", host="0.0.0.0", port=8000, timeout_keep_alive=600)
