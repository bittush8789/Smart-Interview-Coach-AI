from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from .routes import router as interview_router
import uvicorn

app = FastAPI(title="Smart Interview Coach AI")

# Configure CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(interview_router, prefix="/api")

@app.get("/")
async def root():
    return {"message": "Smart Interview Coach AI API is running"}

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8000)
