from fastapi import FastAPI
from src.database import engine, Base
from src.routers import auth_router, batch_router, session_router, monitoring_router

# ✅ Create tables
Base.metadata.create_all(bind=engine)

# ✅ Create app FIRST
app = FastAPI(
    title="SkillBridge Attendance API",
    version="1.0.0",
    description="Backend API for the SkillBridge state-level skilling programme",
)

# ✅ Register routers (clean order)

# Auth routes
app.include_router(auth_router.router)

# Monitoring token route (/auth/monitoring-token)
app.include_router(monitoring_router.router, prefix="/auth")

# Batch routes
app.include_router(batch_router.router)

# Session + Attendance routes
app.include_router(session_router.router)

# Monitoring read-only routes
app.include_router(monitoring_router.monitoring_router)


# ✅ Health check
@app.get("/", tags=["Health"])
def root():
    return {
        "message": "SkillBridge API is running",
        "docs": "/docs"
    }