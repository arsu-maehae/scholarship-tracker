import os

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

from catalogue import router as catalogue_router
from database import MODE, engine
from settings import frontend_origin


def create_app(mode, origin=None):
    """The API. In public mode the tracker routes are never imported or mounted,
    and only the one frontend origin may read the catalogue from a browser."""
    public = mode == "public"
    app = FastAPI(title="Scholarship Tracker API", version="0.5.0")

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
        return {'status': 'ok'} if public else {'status': 'ok', 'database': name}

    if public:
        app.add_middleware(CORSMiddleware, allow_origins=[origin], allow_methods=['GET'])
    else:
        from tracker import router as tracker_router
        app.include_router(tracker_router)
    app.include_router(catalogue_router)
    return app


app = create_app(MODE, frontend_origin(os.environ) if MODE == "public" else None)
