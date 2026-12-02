from typing import Annotated

from fastapi import APIRouter
from pydantic import BaseModel, Field

router = APIRouter(tags=["Оценки"])


class GradeInput(BaseModel):
    grades: list[Annotated[int, Field(ge=2, le=5)]] = Field(min_length=1)


@router.post("/grades/summary")
def summarize_grades(data: GradeInput):
    grades = data.grades
    total = sum(grades)
    average = round(total / len(grades), 2)
    labels = {2: "Неудовлетворительно", 3: "Удовлетворительно", 4: "Хорошо", 5: "Отлично"}
    return {
        "labels": [labels[grade] for grade in grades],
        "count": len(grades),
        "total": total,
        "average": average,
        "fails": grades.count(2),
        "first_fail_position": grades.index(2) + 1 if 2 in grades else None,
        "passed": average >= 3,
    }
