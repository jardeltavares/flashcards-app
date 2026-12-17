from contextlib import asynccontextmanager
import os
import logging
import traceback
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, FileResponse
from fastapi.staticfiles import StaticFiles
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.util import get_remote_address
from slowapi.errors import RateLimitExceeded
from app.core.config import settings
from app.db.session import Base, engine, SessionLocal
from app.models.models import User, RoleEnum, Role, UserSettings
from app.core.security import hash_password
from app.api.routes import auth, users, decks, cards, study, admin

LOG_DIR = os.path.join(os.path.dirname(__file__), '..', 'logs')
os.makedirs(LOG_DIR, exist_ok=True)
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s %(levelname)s %(name)s %(message)s',
    handlers=[
        logging.FileHandler(os.path.join(LOG_DIR, 'app.log'), encoding='utf-8'),
        logging.StreamHandler(),
    ],
)
logger = logging.getLogger('flashcards')


def init_admin():
    db = SessionLocal()
    try:
        for name, description in [("admin", "Administrador do sistema"), ("user", "Usuário comum")]:
            if not db.query(Role).filter(Role.name == name).first():
                db.add(Role(name=name, description=description))
        existing = db.query(User).filter(User.email == settings.ADMIN_EMAIL.lower()).first()
        if not existing:
            admin = User(email=settings.ADMIN_EMAIL.lower(), name=settings.ADMIN_NAME,
                         password_hash=hash_password(settings.ADMIN_PASSWORD), role=RoleEnum.admin)
            db.add(admin)
            db.flush()
            db.add(UserSettings(user_id=admin.id))
            db.commit()
    finally:
        db.close()


@asynccontextmanager
async def lifespan(app: FastAPI):
    Base.metadata.create_all(bind=engine)
    init_admin()
    yield


limiter = Limiter(key_func=get_remote_address, default_limits=[f'{settings.RATE_LIMIT_PER_MINUTE}/minute'])

app = FastAPI(title=settings.APP_NAME, version='1.0.0', lifespan=lifespan,
              docs_url='/docs', redoc_url='/redoc', openapi_url='/openapi.json')
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)
app.add_middleware(CORSMiddleware, allow_origins=settings.cors_origins, allow_credentials=True,
                   allow_methods=['*'], allow_headers=['*'])

app.include_router(auth.router, prefix='/api')
app.include_router(users.router, prefix='/api')
app.include_router(decks.router, prefix='/api')
app.include_router(cards.router, prefix='/api')
app.include_router(study.router, prefix='/api')
app.include_router(admin.router, prefix='/api')


@app.get('/health')
def health():
    return {'status': 'ok', 'app': settings.APP_NAME}


@app.exception_handler(Exception)
async def generic_handler(request: Request, exc: Exception):
    logger.exception('Unhandled error on %s %s', request.method, request.url.path)
    return JSONResponse(status_code=500, content={'detail': 'Erro interno do servidor'})


FRONTEND_DIST = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', 'frontend', 'dist'))
if os.path.isdir(FRONTEND_DIST):
    assets_dir = os.path.join(FRONTEND_DIST, 'assets')
    if os.path.isdir(assets_dir):
        app.mount('/assets', StaticFiles(directory=assets_dir), name='assets')

    @app.get('/{full_path:path}')
    async def spa_fallback(full_path: str):
        if full_path.startswith('api/'):
            return JSONResponse(status_code=404, content={'detail': 'Não encontrado'})
        candidate = os.path.join(FRONTEND_DIST, full_path)
        if full_path and os.path.isfile(candidate):
            return FileResponse(candidate)
        return FileResponse(os.path.join(FRONTEND_DIST, 'index.html'))
