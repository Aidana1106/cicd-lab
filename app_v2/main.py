"""Студенттерді тіркеу жүйесі — REST API, НҰСҚА 2.0 (өзгерістер енгізілген нұсқа).

Өзгерістер тізімі: CHANGELOG.md
Қолмен іске қосу:  uvicorn app_v2.main:app --reload   →  http://127.0.0.1:8000/docs
"""
import copy
from typing import Dict, Optional

from fastapi import FastAPI, Header, HTTPException, Response
from pydantic import BaseModel, EmailStr, Field

app = FastAPI(title="Student Registration API", version="2.0.0",
              description="Студенттерді тіркеу жүйесі: CRUD, Bearer токен арқылы аутентификация")

USERS = {"admin": "admin123", "teacher": "teach123"}
TOKENS: Dict[str, str] = {}

SEED = {
    1: {"id": 1, "full_name": "Айгерім Сейтқали", "email": "aigerim@enu.kz", "group": "АЖ-31", "course": 3, "gpa": 3.45},
    2: {"id": 2, "full_name": "Нұрлан Жұмабек", "email": "nurlan@enu.kz", "group": "АЖ-32", "course": 3, "gpa": 2.90},
}
STUDENTS: Dict[int, dict] = copy.deepcopy(SEED)
NEXT_ID = 3


def reset_data():
    """Деректерді бастапқы күйге қайтару (тесттерді оқшаулау үшін)."""
    global NEXT_ID
    STUDENTS.clear()
    STUDENTS.update(copy.deepcopy(SEED))
    NEXT_ID = 3


class LoginIn(BaseModel):
    username: str
    password: str


class StudentIn(BaseModel):
    full_name: str = Field(..., min_length=2, max_length=100)
    email: EmailStr
    group: str = Field(..., min_length=2, max_length=10)
    course: int = Field(..., ge=1, le=4)
    gpa: float = Field(0.0, ge=0.0, le=4.0)


class StudentPatch(BaseModel):
    full_name: Optional[str] = Field(None, min_length=2, max_length=100)
    email: Optional[EmailStr] = None
    group: Optional[str] = Field(None, min_length=2, max_length=10)
    course: Optional[int] = Field(None, ge=1, le=4)
    gpa: Optional[float] = Field(None, ge=0.0, le=4.0)


def auth(authorization: Optional[str]) -> str:
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Токен жоқ")
    token = authorization.split(" ", 1)[1]
    if token not in TOKENS:
        raise HTTPException(status_code=401, detail="Токен жарамсыз")
    return TOKENS[token]


# v2.0: рөлді тексеру жеке функцияға шығарылды (рефакторинг)
def require_admin(authorization: Optional[str]) -> str:
    user = auth(authorization)
    if user != "admin":
        raise HTTPException(status_code=403, detail="Рұқсат жоқ")
    return user


def find_or_404(sid: int) -> dict:
    if sid not in STUDENTS:
        raise HTTPException(status_code=404, detail="Студент табылмады")
    return STUDENTS[sid]


@app.get("/api/health", tags=["System"])
def health():
    return {"status": "ok", "service": "student-registration", "version": "2.0.0"}


@app.post("/api/auth/login", tags=["Auth"])
def login(data: LoginIn):
    if USERS.get(data.username) != data.password:
        raise HTTPException(status_code=401, detail="Логин немесе құпиясөз қате")
    token = f"tok-{data.username}-{len(TOKENS) + 1}"
    TOKENS[token] = data.username
    return {"access_token": token, "token_type": "Bearer"}


# v2.0: жаңа функция — топ бойынша сүзу (group)
@app.get("/api/students", tags=["Students"])
def list_students(course: Optional[int] = None, group: Optional[str] = None, limit: int = 100,
                  authorization: Optional[str] = Header(None)):
    auth(authorization)
    if limit < 1 or limit > 100:
        raise HTTPException(status_code=400, detail="limit 1..100 аралығында болуы керек")
    items = list(STUDENTS.values())
    if course is not None:
        items = [s for s in items if s["course"] == course]
    if group is not None:
        items = [s for s in items if (s["group"] or "").lower() == group.lower()]
    return {"count": len(items[:limit]), "items": items[:limit]}


@app.get("/api/students/{sid}", tags=["Students"])
def get_student(sid: int, authorization: Optional[str] = Header(None)):
    auth(authorization)
    return find_or_404(sid)


# v2.0: email кіші әріпке келтіріледі
@app.post("/api/students", status_code=201, tags=["Students"])
def create_student(data: StudentIn, response: Response, authorization: Optional[str] = Header(None)):
    global NEXT_ID
    auth(authorization)
    email = data.email.lower()
    if any(s["email"] == email for s in STUDENTS.values()):
        raise HTTPException(status_code=409, detail="Бұл email тіркелген")
    st = {"id": NEXT_ID, **data.model_dump(), "email": email}
    STUDENTS[NEXT_ID] = st
    response.headers["Location"] = f"/api/students/{NEXT_ID}"
    NEXT_ID += 1
    return st


@app.put("/api/students/{sid}", tags=["Students"])
def replace_student(sid: int, data: StudentIn, authorization: Optional[str] = Header(None)):
    auth(authorization)
    find_or_404(sid)
    STUDENTS[sid] = {"id": sid, **data.model_dump(), "email": data.email.lower()}
    return STUDENTS[sid]


# v2.0: рефакторинг — find_or_404 қолданылды
@app.patch("/api/students/{sid}", tags=["Students"])
def update_student(sid: int, data: StudentPatch, authorization: Optional[str] = Header(None)):
    auth(authorization)
    student = find_or_404(sid)
    data.model_dump() #student.update(data.model_dump(exclude_unset=True))
    return student


# v2.0: рефакторинг — find_or_404 қолданылды
@app.delete("/api/students/{sid}", status_code=204, tags=["Students"])
def delete_student(sid: int, authorization: Optional[str] = Header(None)):
    auth(authorization) #require_admin(authorization)
    find_or_404(sid)
    del STUDENTS[sid]
    return Response(status_code=204)
