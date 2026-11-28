from fastapi import FastAPI, HTTPException
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
from database import engine

app = FastAPI(title="Scholarship Tracker API", version="0.4.0")

@app.get('/health')
def health():
    return {'status': 'ok'}

@app.get('/health/db')
def database_health():
    try:
        with engine.connect() as connection:
            name = connection.execute(text('SELECT current_database()')).scalar_one()
    except SQLAlchemyError:
        raise HTTPException(status_code=503, detail='Database connection unavailable') from None
    return {'status': 'ok', 'database': name}

from tracker import router as tracker_router
app.include_router(tracker_router)
from catalogue import router as catalogue_router
app.include_router(catalogue_router)
