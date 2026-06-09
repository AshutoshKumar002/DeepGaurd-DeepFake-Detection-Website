from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.routes import detect  # Ensure 'app' is a package (i.e., has __init__.py)
from app.logging_config import setup_logging

setup_logging()

app = FastAPI()

# CORS middleware to allow frontend connection
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:3000",
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "http://localhost:5174",
        "http://127.0.0.1:5174",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include the detection routes
app.include_router(detect.router, prefix="/api")

# Optional root endpoint for testing
@app.get("/")
def root():
    return {"message": "Backend is running!"}
