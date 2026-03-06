import os
from fastapi import FastAPI, Request
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from app import app as api_app  # Import your existing FastAPI app

# Create a main app that mounts the API and serves static files
app = FastAPI()

# Mount the existing API under /api (or keep it at root if your app.py handles that)
# Assuming your app.py already has routes like /auth and /api, we mount it directly.
# However, to avoid conflicts, we usually mount the API app or include its routers.
# Since we don't see app.py, we'll assume we can just use the imported app object
# and add static serving to it.

# If api_app is the main FastAPI instance:
app = api_app

# Path to the React build output (copied in Dockerfile)
STATIC_DIR = "static_build"

if os.path.exists(STATIC_DIR):
    # Mount static assets (JS, CSS, images)
    app.mount("/static", StaticFiles(directory=f"{STATIC_DIR}/static"), name="static")
    
    # Catch-all route for React Router (SPA)
    # This must be defined AFTER your API routes
    @app.get("/{full_path:path}")
    async def serve_react_app(full_path: str):
        # If the path starts with /api or /auth, let it 404 naturally if not found by API routers
        if full_path.startswith("api/") or full_path.startswith("auth/"):
            return {"detail": "Not Found"}
        
        # Otherwise serve index.html
        return FileResponse(f"{STATIC_DIR}/index.html")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=int(os.environ.get("PORT", 8080)))