from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from src.config.firebase import firebase_config
from src.routes import albums, artists, home, playlists, search, song, users

app = FastAPI(
    title="Huoo API", description="Backend API for Huoo music player", version="0.1.0"
)


# Initialize Firebase on startup
@app.on_event("startup")
async def startup_event():
    """Initialize Firebase when the app starts"""
    try:
        firebase_config.initialize_app()
        print("✅ Firebase initialized successfully")
    except Exception as e:
        print(f"❌ Failed to initialize Firebase: {e}")
        raise


app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # frontend url in production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(users.router)
app.include_router(search.router)
app.include_router(home.router)
app.include_router(playlists.router)
app.include_router(song.router)
app.include_router(albums.router)
app.include_router(artists.router)


@app.get("/")
async def root():
    return {"message": "Welcome to Huoo API"}


@app.get("/health")
async def health_check():
    return {"status": "healthy"}
