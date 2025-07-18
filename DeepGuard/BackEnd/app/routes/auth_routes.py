from fastapi import APIRouter, HTTPException, Depends
from fastapi.security import OAuth2PasswordRequestForm
from app.auth.user_db import get_user, add_user
from app.auth.hashing import hash_password, verify_password
from app.auth.auth import create_access_token
from pydantic import BaseModel

router = APIRouter()

class Signup(BaseModel):
    username: str
    password: str

@router.post("/signup")
def signup(data: Signup):
    if get_user(data.username):
        raise HTTPException(status_code=400, detail="User exists")
    hashed = hash_password(data.password)
    add_user(data.username, hashed)
    return {"msg": "User created"}

@router.post("/login")
def login(form_data: OAuth2PasswordRequestForm = Depends()):
    user = get_user(form_data.username)
    if not user or not verify_password(form_data.password, user['hashed_password']):
        raise HTTPException(status_code=401, detail="Invalid creds")
    token = create_access_token({"sub": form_data.username})
    return {"access_token": token, "token_type": "bearer"}