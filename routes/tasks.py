from uuid import UUID

from celery import states
from fastapi import APIRouter

from tasks import celery_app


router = APIRouter(prefix="/tasks")


@router.get("/{task_id}")
def task_status(task_id: UUID):
    task = celery_app.AsyncResult(str(task_id))
    status = task.state
    response = {"task_id": task.id, "status": status}
    if status == states.SUCCESS:
        response["result"] = task.result
    return response
