from contextlib import asynccontextmanager
from pathlib import Path
from fastapi import FastAPI
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from backend.services.database import Base, SessionLocal, engine
from backend.services.models import Usuario
from backend.routes import auth, denuncias
from backend.services.security import hash_senha


def _inicializar_banco_e_dpo():
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        dpo_padrao = db.query(Usuario).filter(Usuario.email == "dpo@empresa.com.br").first()
        if not dpo_padrao:
            novo_dpo = Usuario(
                nome="Encarregado de Dados (DPO)",
                email="dpo@empresa.com.br",
                senha_hash=hash_senha("Lgpd@2026!"),
                perfil="DPO",
            )
            db.add(novo_dpo)
            db.commit()
    finally:
        db.close()


@asynccontextmanager
async def lifespan(app: FastAPI):
    _inicializar_banco_e_dpo()
    yield


app = FastAPI(
    title="Sistema de Denúncias LGPD",
    description="Canal seguro para relato e tratamento de incidentes de dados pessoais (PI VI-B).",
    version="1.0.0",
    lifespan=lifespan,
)

app.include_router(auth.router)
app.include_router(denuncias.router)

FRONTEND_DIR = Path(__file__).resolve().parent.parent / "frontend"
app.mount("/static", StaticFiles(directory=str(FRONTEND_DIR)), name="static")


@app.get("/", include_in_schema=False)
def servir_frontend():
    return FileResponse(str(FRONTEND_DIR / "index.html"))