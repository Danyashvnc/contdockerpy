from typing import Annotated

from fastapi import Depends, HTTPException
from jose import jwt, JWTError

from database import DbSession
from models import User, UserRole
from security import oauth2_scheme, SECRET_KEY, ALGORITHM

def get_current_user(token: Annotated[str, Depends(oauth2_scheme)], session: DbSession):
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        user_id = int(payload["sub"])
    except (JWTError, KeyError, TypeError, ValueError):
        raise HTTPException(401, "Недействительный токен")
    user = session.get(User, user_id)
    if user is None:
        raise HTTPException(401, "Не найден")
    return user


CurrentUser = Annotated[User, Depends(get_current_user)]


def require_role(*allowed_roles: UserRole):
    def role_checker(current_user: CurrentUser):
        if current_user.role not in allowed_roles:
            raise HTTPException(403, "Недостаточно прав")
        return current_user

    return role_checker


AdminUser = Annotated[User, Depends(require_role(UserRole.ADMIN))]
