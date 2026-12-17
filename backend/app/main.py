from fastapi import FastAPI
from app.routes.admin_datasets import router as admin_datasets_router
from app.routes.statistics import router as statistics_router
from app.routes.admin_academic_years import router as admin_academic_years_router


app = FastAPI(
    title="Placement Cell Statistics API",
    version="1.0.0",
)

app.include_router(statistics_router)
app.include_router(admin_datasets_router)
app.include_router(admin_academic_years_router)


@app.get("/")
def root():
    return {
        "message": "Placement Cell Statistics API",
        "status": "running",
    }