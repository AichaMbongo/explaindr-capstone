"""Auth & user management routes."""

from fastapi import APIRouter, HTTPException, Request, Depends
from access_control import administrator
from pydantic import BaseModel
from typing import Optional
from database import create_user, verify_user, get_active_user, get_all_users, update_user

router = APIRouter(prefix="/api", tags=["auth"])


class UserRegister(BaseModel):
    username: str
    password: str
    full_name: str
    role: Optional[str] = "clinician"

class UserLogin(BaseModel):
    username: str
    password: str

class UserUpdateBody(BaseModel):
    full_name: Optional[str] = None
    role: Optional[str] = None
    status: Optional[str] = None


@router.post("/auth/register")
def register_user(user: UserRegister):
    if user.role and user.role not in ("clinician", "admin"):
        raise HTTPException(400, "Role must be 'clinician' or 'admin'.")
    if user.role != "clinician":
        raise HTTPException(403, "Public registration is for pending clinician accounts only.")
    status = "pending"
    try:
        return create_user(user.username, user.password, user.full_name, user.role or "clinician", status)
    except ValueError as e:
        raise HTTPException(409, str(e))


@router.post("/auth/login")
def login_user(user: UserLogin, request: Request):
    result = verify_user(user.username, user.password)
    if not result:
        raise HTTPException(401, "Invalid username or password.")
    if "error" in result:
        if result["error"] == "pending":
            raise HTTPException(403, "Your account is pending approval by an administrator.")
        else:
            raise HTTPException(403, "Your account has been deactivated. Contact an administrator.")
    request.session["user_id"] = result["id"]
    return result


@router.get("/auth/session")
def current_session(request: Request):
    user_id = request.session.get("user_id")
    if not user_id:
        raise HTTPException(401, "No active session.")

    user = get_active_user(user_id)
    if not user:
        request.session.clear()
        raise HTTPException(401, "Session is no longer valid.")
    return user


@router.post("/auth/logout")
def logout_user(request: Request):
    request.session.clear()
    return {"ok": True}


@router.get("/admin/users", dependencies=[Depends(administrator)])
def list_users():
    return get_all_users()


@router.post("/admin/users", dependencies=[Depends(administrator)])
def admin_create_user(user: UserRegister):
    try:
        return create_user(user.username, user.password, user.full_name, user.role or "clinician", "active")
    except ValueError as e:
        raise HTTPException(409, str(e))


@router.put("/admin/users/{user_id}", dependencies=[Depends(administrator)])
def admin_update_user(user_id: int, body: UserUpdateBody):
    updated = update_user(user_id, body.full_name, body.role, body.status)
    if not updated:
        raise HTTPException(404, "User not found.")
    return updated


@router.get("/admin/stats", dependencies=[Depends(administrator)])
def admin_stats():
    from database import get_admin_stats
    return get_admin_stats()
