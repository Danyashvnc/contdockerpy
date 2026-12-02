from fastapi import Depends, FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from slowapi import _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

from database import DbSession
from dependencies import CurrentUser, require_role
from graphql_schema import graphql_router
from limiter import limiter
from models import User, UserRole
from routes import admin, auth, catalog, grades, tasks
from schemas import UserPublic

app = FastAPI(title="КТ 6 · Каталог и заказы")
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["https://newlxp.ru", "http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

for router in (auth.router, admin.router, catalog.router, grades.router, tasks.router):
    app.include_router(router)
app.include_router(graphql_router, prefix="/graphql")
for path in ("/register", "/users"):
    app.add_api_route(path, auth.register, methods=["POST"], include_in_schema=False)


@app.get("/health")
def health(session: DbSession):
    try:
        session.execute(text("SELECT 1"))
    except SQLAlchemyError as error:
        raise HTTPException(503, "База данных недоступна") from error
    return {"status": "ok", "database": session.bind.dialect.name}


@app.get("/profile", response_model=UserPublic)
def profile(current_user: CurrentUser):
    return current_user


@app.get("/moderate")
def moderate_page(current_user: User = Depends(require_role(UserRole.ADMIN, UserRole.MODERATOR))):
    return {"message": "Страница модератора", "user_email": current_user.email}
