from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from .routers.land_records import router as land_records_router

app = FastAPI(title="Land Record Digitization API", version="1.0.0")

# Enable CORS for frontend integration
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include the land record routes matching your frontend specifications
app.include_router(land_records_router)

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("server:app", host="127.0.0.1", port=8000, reload=True)