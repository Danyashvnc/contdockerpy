from fastapi import APIRouter, HTTPException

from database import DbSession
from dependencies import AdminUser
from models import User
from schemas import RoleUpdate

router = APIRouter(prefix="/admin")

@router.get("/stats")
def get_stats(current_user: AdminUser):
    return {"message": "Секретная статистика админа", "admin_email": current_user.email}

@router.patch("/users/{user_id}/role")
def update_user_role(user_id: int, data: RoleUpdate, admin: AdminUser, session: DbSession):
    user = session.get(User, user_id)
    if user is None:
        raise HTTPException(404, "Пользователь не найден")

    user.role = data.role.value
    session.commit()
    return {"message": "Роль обновлена", "role": user.role}
