from fastapi import FastAPI
from database import Base, engine
from routers import auth, transactions, analytics   # 👈 ADD analytics import

# Create database tables
Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="Finance Intelligence System",
    swagger_ui_parameters={"persistAuthorization": True}  # Keeps token saved in Swagger
)

# Register routers
app.include_router(auth.router)
app.include_router(transactions.router)
app.include_router(analytics.router)  # 👈 ADD this line

@app.get("/")
def home():
    return {"status": "Running", "project": "Finance Intelligence System"}


