from fastapi import Depends, FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
import psycopg

from .config import settings
from .db import user_connection
from .security import current_user
from .workspace_routes import router as workspace_router
from .billing_routes import router as billing_router

app = FastAPI(
    title="Vantora API",
    version="1.0.0",
    docs_url=None if settings.environment == "production" else "/docs",
    redoc_url=None if settings.environment == "production" else "/redoc",
    openapi_url=None if settings.environment == "production" else "/openapi.json",
)
app.include_router(workspace_router)
app.include_router(billing_router)
app.add_middleware(
    CORSMiddleware,
    allow_origins=[x.strip() for x in settings.cors_origins.split(",") if x.strip()],
    allow_credentials=True,
    allow_methods=["GET", "POST", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type"],
)

@app.middleware("http")
async def add_security_headers(request, call_next):
    response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Referrer-Policy"] = "no-referrer"
    response.headers["Permissions-Policy"] = "camera=(), microphone=(), geolocation=()"
    if request.url.path.startswith("/api/"):
        response.headers["Cache-Control"] = "no-store"
    return response

class WorkspaceCreate(BaseModel):
    name: str = Field(min_length=2, max_length=160)
    country_code: str = Field(default="BD", pattern="^[A-Za-z]{2}$")

@app.get("/health")
def health():
    return {"status": "ok", "service": "vantora-api", "version": "1.0.0"}

@app.get("/ready")
def readiness():
    try:
        with psycopg.connect(settings.database_url, connect_timeout=5) as conn:
            conn.execute("select 1")
    except psycopg.Error as exc:
        raise HTTPException(status_code=503, detail="Database unavailable") from exc
    return {"status": "ready", "service": "vantora-api"}

@app.get("/api/v1/workspaces")
def list_workspaces(user_id: str = Depends(current_user)):
    with user_connection(user_id) as conn:
        rows = conn.execute(
            "select c.id,c.name,c.country_code,m.role from public.companies c "
            "join public.company_members m on m.company_id=c.id "
            "where m.user_id=%s order by c.created_at",
            (user_id,),
        ).fetchall()
    return {"items": rows}

@app.post("/api/v1/workspaces", status_code=201)
def create_workspace(payload: WorkspaceCreate, user_id: str = Depends(current_user)):
    with user_connection(user_id) as conn:
        row = conn.execute(
            "insert into public.companies(name,country_code,owner_user_id) "
            "values(%s,%s,%s) returning id,name,country_code",
            (payload.name.strip(), payload.country_code.upper(), user_id),
        ).fetchone()
        conn.execute(
            "insert into public.company_members(company_id,user_id,role) values(%s,%s,'owner')",
            (row["id"], user_id),
        )
    return row

@app.get("/api/v1/dashboard/summary")
def dashboard_summary(company_id: str, user_id: str = Depends(current_user)):
    with user_connection(user_id) as conn:
        row = conn.execute(
            "select coalesce(sum(revenue),0) as revenue, "
            "coalesce(sum(units),0) as units, "
            "coalesce(sum(gross_profit),0) as gross_profit "
            "from public.sales_records where company_id=%s",
            (company_id,),
        ).fetchone()
    revenue = float(row["revenue"])
    profit = float(row["gross_profit"])
    return {**row, "gross_margin_pct": round(profit / revenue * 100, 2) if revenue else 0}
