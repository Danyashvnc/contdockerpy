import strawberry
from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from graphql import GraphQLError
from strawberry.fastapi import GraphQLRouter
from strawberry.types import Info

from database import DbSession
from dependencies import get_current_user


bearer = HTTPBearer(auto_error=False)


def graphql_context(
    session: DbSession,
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer),
) -> dict:
    user = get_current_user(credentials.credentials, session) if credentials else None
    return {"user": user}


@strawberry.type
class UserProfile:
    id: int
    email: str
    role: str


@strawberry.type
class Query:
    @strawberry.field
    def me(self, info: Info) -> UserProfile:
        user = info.context["user"]
        if user is None:
            raise GraphQLError("Нужен JWT из POST /auth/login")
        return UserProfile(id=user.id, email=user.email, role=user.role)


graphql_router = GraphQLRouter(strawberry.Schema(query=Query), context_getter=graphql_context)
