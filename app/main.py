from fastapi import FastAPI,Request
from fastapi.responses import JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from importlib import import_module
from app.core.config import get_settings
def create_app():
    app=FastAPI(title='AFTERTRACE v2');app.add_middleware(CORSMiddleware,allow_origins=get_settings().cors_origins,allow_methods=['*'],allow_headers=['*'])
    for name in 'auth admin cases chat correlations dashboard dna evidence ingestion initialization investigations public_reports quality reports search sightings synthetic_records tasks'.split():
        app.include_router(import_module('app.api.v1.'+name).router,prefix='/api/v1/'+name,tags=[name])
    @app.middleware("http")
    async def protect_running_correlation(request:Request,call_next):
        from app.services.correlation.jobs import status
        if request.method in ("POST","PATCH","DELETE","PUT") and request.url.path.startswith("/api/v1/") and request.url.path not in ("/api/v1/auth/login","/api/v1/correlations/run") and status()["status"]=="running":
            return JSONResponse(status_code=409,content={"detail":"Correlation is running. Wait for completion before changing records."})
        return await call_next(request)
    @app.exception_handler(ValueError)
    @app.exception_handler(KeyError)
    async def invalid(request:Request,exc:Exception):return JSONResponse(status_code=422,content={'detail':str(exc)})
    @app.get('/health')
    def health():return {'status':'ok','offline':True}
    return app
app=create_app()
