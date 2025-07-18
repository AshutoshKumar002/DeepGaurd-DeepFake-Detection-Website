from pydantic import BaseModel
from fastapi import UploadFile

class DetectionRequest(BaseModel):
    pass  # Not used directly; handled by UploadFile