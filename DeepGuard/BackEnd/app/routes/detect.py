from fastapi import APIRouter, UploadFile, File, Depends, HTTPException, status, Form
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
from passlib.context import CryptContext
from jose import JWTError, jwt
from datetime import datetime, timedelta
from typing import Optional
import os
import json
import numpy as np

from app.models.mesonet import build_meso
from app.utils.image_utils import preprocess_image

# ✅ REMOVE app = FastAPI()
router = APIRouter()  # 🔥 Don't set prefix here

# JWT Config
SECRET_KEY = "your_secret_key_here"
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 30

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/login")  # ✅ correct

# Fake file-based DB
USER_DB_FILE = "logs/user_db.json"
os.makedirs("logs", exist_ok=True)
if not os.path.exists(USER_DB_FILE):
    with open(USER_DB_FILE, "w") as f:
        json.dump({}, f)

# Load model
model = build_meso()
weights_path = "app/models/weights/Meso4.h5"
if not os.path.exists(weights_path):
    raise FileNotFoundError(f"Model weights not found at: {weights_path}")
model.load_weights(weights_path)

# Helpers
def verify_password(plain, hashed):
    return pwd_context.verify(plain, hashed)

def get_password_hash(password):
    return pwd_context.hash(password)

def create_access_token(data: dict, expires_delta: Optional[timedelta] = None):
    to_encode = data.copy()
    expire = datetime.utcnow() + (expires_delta or timedelta(minutes=15))
    to_encode.update({"exp": expire})
    return jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)

def load_users():
    with open(USER_DB_FILE, "r") as f:
        return json.load(f)

def save_users(users):
    with open(USER_DB_FILE, "w") as f:
        json.dump(users, f, indent=2)

async def get_current_user(token: str = Depends(oauth2_scheme)):
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        username: str = payload.get("sub")
        if not username:
            raise HTTPException(status_code=401, detail="Invalid token")
        users = load_users()
        if username not in users:
            raise HTTPException(status_code=401, detail="User not found")
        return {"username": username}
    except JWTError:
        raise HTTPException(status_code=401, detail="Token verification failed")

# --- Routes ---
@router.post("/signup")
async def signup(username: str = Form(...), password: str = Form(...)):
    users = load_users()
    if username in users:
        raise HTTPException(status_code=400, detail="User already exists")
    users[username] = get_password_hash(password)
    save_users(users)
    return {"msg": "User created successfully"}

@router.post("/login")
async def login(form_data: OAuth2PasswordRequestForm = Depends()):
    users = load_users()
    user = users.get(form_data.username)
    if not user or not verify_password(form_data.password, user):
        raise HTTPException(status_code=400, detail="Incorrect username or password")
    token = create_access_token(
        data={"sub": form_data.username},
        expires_delta=timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    )
    return {"access_token": token, "token_type": "bearer"}

@router.post("/detect")
async def detect_image(
    file: UploadFile = File(...),
    user: dict = Depends(get_current_user)
):
    try:
        image_bytes = await file.read()
        img_tensor = preprocess_image(image_bytes)
        prediction = model.predict(img_tensor)[0][0]
        label = "deepfake" if prediction > 0.5 else "real"
        confidence = float(prediction)

        log_entry = {
            "username": user["username"],
            "filename": file.filename,
            "label": label,
            "confidence": round(confidence, 4),
            "type": "image",
            "timestamp": datetime.utcnow().isoformat()
        }

        log_file = "logs/detection_log.json"
        logs = []
        if os.path.exists(log_file):
            try:
                with open(log_file, "r", encoding="utf-8") as f:
                    logs = json.load(f)
            except json.JSONDecodeError:
                logs = []

        logs.append(log_entry)
        with open(log_file, "w", encoding="utf-8") as f:
            json.dump(logs, f, indent=2)

        return {
            "label": label,
            "confidence": round(confidence, 4),
            "filename": file.filename
        }

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Detection error: {str(e)}")
