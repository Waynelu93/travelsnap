from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import JSONResponse
import os
import time

from .config import get_settings
from .database import init_db
from .routers import auth, places, upload, generate, gallery, photo_sets
from .logging_config import setup_logging, get_logger

settings = get_settings()

# Initialize logging
logger = setup_logging(log_level=settings.log_level)

# Initialize FastAPI app
app = FastAPI(
    title="补打卡 API",
    description="Travel Check-in Photo Generator with AI",
    version="1.0.0"
)

# Add logging middleware
@app.middleware("http")
async def log_requests(request: Request, call_next):
    """Log all HTTP requests with timing information"""
    start_time = time.time()
    
    # Log the incoming request
    logger.info(f"Incoming {request.method} {request.url.path}")
    
    # Process the request
    try:
        response = await call_next(request)
        
        # Calculate request duration
        duration = time.time() - start_time
        
        # Log the response
        logger.info(
            f"Completed {request.method} {request.url.path} - "
            f"Status: {response.status_code} - Duration: {duration:.3f}s"
        )
        
        return response
    except Exception as e:
        duration = time.time() - start_time
        logger.error(
            f"Error processing {request.method} {request.url.path} - "
            f"Duration: {duration:.3f}s - Error: {str(e)}",
            exc_info=True
        )
        raise

# Configure CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=[settings.frontend_url, "http://localhost:5173", "http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Initialize database
logger.info("Initializing database...")
init_db()
logger.info("Database initialized successfully")

# Ensure upload directories exist
logger.info("Setting up upload directories...")
os.makedirs(settings.upload_dir, exist_ok=True)
os.makedirs(os.path.join(settings.upload_dir, "generated"), exist_ok=True)
logger.info(f"Upload directory: {os.path.abspath(settings.upload_dir)}")

# Mount static files for uploads
app.mount("/uploads", StaticFiles(directory=settings.upload_dir), name="uploads")
logger.info("Static files mounted at /uploads")

# Include routers
logger.info("Loading routers...")
app.include_router(auth.router)
app.include_router(places.router)
app.include_router(upload.router)
app.include_router(photo_sets.router)
app.include_router(generate.router)
app.include_router(gallery.router)
logger.info("All routers loaded successfully")


@app.on_event("startup")
async def startup_event():
    """Log application startup"""
    logger.info("🚀 Application startup complete!")
    logger.info(f"Frontend URL: {settings.frontend_url}")
    logger.info(f"Backend URL: {settings.backend_url}")
    logger.info("API documentation available at /docs")


@app.on_event("shutdown")
async def shutdown_event():
    """Log application shutdown"""
    logger.info("Application shutting down...")


@app.get("/")
async def root():
    """Root endpoint"""
    logger.debug("Root endpoint accessed")
    return {
        "message": "Welcome to 补打卡 API",
        "docs": "/docs",
        "version": "1.0.0"
    }


@app.get("/health")
async def health_check():
    """Health check endpoint"""
    logger.debug("Health check performed")
    return {"status": "healthy"}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)

