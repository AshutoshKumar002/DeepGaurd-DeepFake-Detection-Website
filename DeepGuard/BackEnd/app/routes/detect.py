from fastapi import APIRouter, UploadFile, File, Depends, HTTPException, Form, Request
from fastapi.security import OAuth2PasswordBearer
from passlib.context import CryptContext
from jose import JWTError, jwt
from datetime import datetime, timedelta
from typing import Optional
import logging
import os, json
from pathlib import Path

from app.models.mesonet import build_meso
from app.utils.image_utils import preprocess_image

router = APIRouter()
logger = logging.getLogger("deepguard.api")

DEEPFAKE_THRESHOLD = 0.75
SUSPICIOUS_THRESHOLD = 0.45

# === JWT & Security ===
SECRET_KEY = os.getenv("SECRET_KEY", "supersecret123")
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 30

pwd_context = CryptContext(schemes=["pbkdf2_sha256"], deprecated="auto")
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/login", auto_error=False)

# === Backend paths ===
BASE_DIR = Path(__file__).resolve().parents[2]
LOG_DIR = BASE_DIR / "logs"
USER_DB_FILE = LOG_DIR / "user_db.json"
LOG_FILE = LOG_DIR / "detection_log.json"
WEIGHTS_PATH = BASE_DIR / "app" / "models" / "weights" / "Meso4.h5"

LOG_DIR.mkdir(parents=True, exist_ok=True)
if not USER_DB_FILE.exists():
    USER_DB_FILE.write_text(json.dumps({}), encoding="utf-8")

# === Model Setup ===
model = build_meso()
if not WEIGHTS_PATH.exists():
    raise FileNotFoundError(f"Model weights not found: {WEIGHTS_PATH}")
model.load_weights(str(WEIGHTS_PATH))
logger.info("MesoNet model loaded", extra={"weights_path": str(WEIGHTS_PATH)})

# === Utility Functions ===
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
    with USER_DB_FILE.open("r", encoding="utf-8") as f:
        return json.load(f)

def save_users(users):
    with USER_DB_FILE.open("w", encoding="utf-8") as f:
        json.dump(users, f, indent=2)


async def parse_form_or_json(request: Request):
    content_type = request.headers.get("content-type", "")
    if content_type.startswith("application/json"):
        body = await request.json()
        return body.get("username"), body.get("password")
    elif content_type.startswith("application/x-www-form-urlencoded"):
        body_bytes = await request.body()
        body_str = body_bytes.decode('utf-8')
        from urllib.parse import parse_qs
        parsed = parse_qs(body_str)
        return parsed.get('username', [None])[0], parsed.get('password', [None])[0]
    else:
        # Fallback to form for multipart
        form = await request.form()
        return form.get("username"), form.get("password")

def is_supported_image(file: UploadFile):
    if file.content_type and file.content_type.startswith("image/"):
        return True
    return Path(file.filename or "").suffix.lower() in {
        ".bmp",
        ".jpeg",
        ".jpg",
        ".png",
        ".webp",
    }

async def get_current_user(token: Optional[str] = Depends(oauth2_scheme)):
    if not token:
        return None
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        username: str = payload.get("sub")
        if not username:
            logger.warning("Token missing subject")
            return None
        users = load_users()
        if username not in users:
            logger.warning("Token user not found", extra={"username": username})
            return None
        return {"username": username}
    except JWTError:
        logger.warning("Token verification failed")
        return None

# === Auth Routes ===
@router.post("/signup")
async def signup(request: Request):
    username, password = await parse_form_or_json(request)
    if not username or not password:
        raise HTTPException(status_code=400, detail="Username and password are required")

    users = load_users()
    if username in users:
        logger.info("Signup rejected: username already taken", extra={"username": username})
        raise HTTPException(status_code=400, detail="Username already taken")

    users[username] = get_password_hash(password)
    save_users(users)
    logger.info("Signup successful", extra={"username": username})
    return {"message": "Signup successful. You can now login."}


@router.post("/login")
async def login(request: Request):
    username, password = await parse_form_or_json(request)
    if not username or not password:
        raise HTTPException(status_code=400, detail="Username and password are required")

    users = load_users()
    user = users.get(username)
    if not user or not verify_password(password, user):
        logger.warning("Login failed", extra={"username": username})
        raise HTTPException(status_code=401, detail="Incorrect credentials")

    token = create_access_token(
        data={"sub": username},
        expires_delta=timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    )
    logger.info("Login successful", extra={"username": username})
    return {"access_token": token, "token_type": "bearer"}

# === Detection Route ===
@router.post("/detect")
async def detect_image(
    file: UploadFile = File(...),
    user: Optional[dict] = Depends(get_current_user)
):
    try:
        if not is_supported_image(file):
            logger.warning(
                "Detection rejected: unsupported media type",
                extra={
                    "username": user["username"] if user else "anonymous",
                    "upload_filename": file.filename,
                    "content_type": file.content_type,
                },
            )
            raise HTTPException(status_code=400, detail="Please upload an image file.")

        image_bytes = await file.read()
        img_tensor = preprocess_image(image_bytes)
        real_score = float(model.predict(img_tensor)[0][0])
        real_score = max(0.0, min(1.0, real_score))
        fake_score = 1.0 - real_score

        if fake_score >= DEEPFAKE_THRESHOLD:
            label = "deepfake"
        elif fake_score >= SUSPICIOUS_THRESHOLD:
            label = "suspicious"
        else:
            label = "low_risk"

        confidence = fake_score
        fake_percentage = round(fake_score * 100, 2)
        authenticity_percentage = round(real_score * 100, 2)
        summary = (
            "100% authentic"
            if label == "low_risk"
            else f"{fake_percentage}% deepfake likelihood"
        )
        verdict = {
            "deepfake": "Likely AI-generated or manipulated",
            "suspicious": "Suspicious; review manually",
            "low_risk": "Low evidence of face manipulation",
        }[label]

        # Logging detection result
        log_entry = {
            "username": user["username"] if user else "anonymous",
            "filename": file.filename,
            "label": label,
            "verdict": verdict,
            "summary": summary,
            "confidence": round(confidence, 4),
            "fake_percentage": fake_percentage,
            "authenticity_percentage": authenticity_percentage,
            "fake_score": round(fake_score, 4),
            "real_score": round(real_score, 4),
            "timestamp": datetime.utcnow().isoformat()
        }

        log_file = LOG_FILE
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

        logger.info(
            "Detection completed",
            extra={
                "username": user["username"] if user else "anonymous",
                "upload_filename": file.filename,
                "label": label,
                "verdict": verdict,
                "confidence": round(confidence, 4),
                "fake_score": round(fake_score, 4),
                "real_score": round(real_score, 4),
                "content_type": file.content_type,
            },
        )

        return {
            "status": "success",
            "label": label,
            "verdict": verdict,
            "summary": summary,
            "fake_percentage": fake_percentage,
            "authenticity_percentage": authenticity_percentage,
            "ai_generated_score": round(fake_score, 4),
            "fake_score": round(fake_score, 4),
            "real_score": round(real_score, 4),
            "confidence": round(confidence, 4),
            "model_scope": "MesoNet detects face manipulation artifacts; it is not a general-purpose AI image detector.",
            "thresholds": {
                "suspicious": SUSPICIOUS_THRESHOLD,
                "deepfake": DEEPFAKE_THRESHOLD,
            },
            "filename": file.filename
        }

    except HTTPException:
        raise
    except Exception as e:
        username = user["username"] if user else "anonymous"
        logger.exception(
            "Detection failed",
            extra={"username": username, "upload_filename": file.filename},
        )
        raise HTTPException(status_code=500, detail=f"Detection failed: {str(e)}")
