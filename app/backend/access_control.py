"""Server-owned session identity and active-role checks."""
from fastapi import Depends, HTTPException, Request
from database import get_active_user


def active_user(request: Request):
    user_id = request.session.get("user_id")
    if type(user_id) is not int:
        raise HTTPException(401, "Sign in to continue.")
    user = get_active_user(user_id)
    if not user:
        request.session.clear()
        raise HTTPException(401, "Your session is no longer active.")
    return user


def clinician(user=Depends(active_user)):
    if user["role"] != "clinician":
        raise HTTPException(403, "An active clinician account is required.")
    return user


def administrator(user=Depends(active_user)):
    if user["role"] != "admin":
        raise HTTPException(403, "An active administrator account is required.")
    return user
