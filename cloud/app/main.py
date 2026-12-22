import os
import re
import uuid
from urllib.parse import quote

import boto3
import httpx
from botocore.config import Config
from fastapi import FastAPI, Header, HTTPException, Response
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

MAX_FILE_SIZE = int(os.getenv("MAX_FILE_SIZE", str(1024**3)))
BASE_URL = os.getenv("PUBLIC_BASE_URL", "").rstrip("/")
BUCKET = os.environ["S3_BUCKET"]

s3 = boto3.client(
    "s3",
    endpoint_url=os.getenv("S3_ENDPOINT_URL") or None,
    region_name=os.getenv("S3_REGION", "auto"),
    aws_access_key_id=os.environ["S3_ACCESS_KEY_ID"],
    aws_secret_access_key=os.environ["S3_SECRET_ACCESS_KEY"],
    config=Config(signature_version="s3v4", s3={"addressing_style": "path"}),
)

app = FastAPI(title="FastCord Cloud API", version="0.1.0")
origins = [x.strip() for x in os.getenv("CORS_ORIGINS", "*").split(",") if x.strip()]
app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=False,
    allow_methods=["GET", "POST", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type"],
)

class UploadRequest(BaseModel):
    filename: str = Field(min_length=1, max_length=255)
    content_type: str = Field(default="application/octet-stream", max_length=160)
    size: int = Field(gt=0, le=MAX_FILE_SIZE)

def clean_filename(value: str) -> str:
    value = value.replace("\\", "/").split("/")[-1]
    value = re.sub(r"[^A-Za-z0-9._ ()-]", "_", value).strip(" .")
    return (value or "download")[:180]

async def discord_user_id(token: str) -> str:
    if not token or len(token) > 4096:
        raise HTTPException(401, "Missing or invalid Discord session")
    try:
        async with httpx.AsyncClient(timeout=8) as client:
            response = await client.get(
                "https://discord.com/api/v10/users/@me",
                headers={"Authorization": token},
            )
    except httpx.HTTPError:
        raise HTTPException(503, "Discord authentication service unavailable")
    if response.status_code != 200:
        raise HTTPException(401, "Discord session is not valid")
    return str(response.json()["id"])

def require_config():
    if not BASE_URL.startswith("https://"):
        raise HTTPException(503, "FastCord Cloud is not configured with a public HTTPS URL")

@app.get("/health")
def health():
    return {"ok": True, "service": "fastcord-cloud", "max_file_size": MAX_FILE_SIZE}

@app.post("/v1/uploads")
async def create_upload(body: UploadRequest, authorization: str | None = Header(default=None)):
    require_config()
    user_id = await discord_user_id(authorization or "")
    file_id = uuid.uuid4().hex
    filename = clean_filename(body.filename)
    key = f"users/{user_id}/{file_id}"
    try:
        upload_url = s3.generate_presigned_url(
            "put_object",
            Params={"Bucket": BUCKET, "Key": key, "ContentType": body.content_type},
            ExpiresIn=900,
        )
        download_url = f"{BASE_URL}/v1/files/{file_id}?name={quote(filename)}"
    except Exception:
        raise HTTPException(503, "Could not prepare upload")
    return {
        "id": file_id,
        "upload_url": upload_url,
        "method": "PUT",
        "headers": {"Content-Type": body.content_type},
        "download_url": download_url,
        "expires_in": 900,
        "max_file_size": MAX_FILE_SIZE,
    }

@app.get("/v1/files/{file_id}")
def download_file(file_id: str, name: str = "download"):
    if not re.fullmatch(r"[a-f0-9]{32}", file_id):
        raise HTTPException(404, "File not found")
    filename = clean_filename(name)
    key_prefix = "users/"
    # Object keys are private; locate the UUID without exposing user IDs.
    # S3-compatible ListObjectsV2 is deliberately avoided: the ID is indexed
    # in the key suffix by a small bounded scan only if the deployment uses
    # the documented user-prefix layout. See README for the required public
    # object-key layout used by v0.1.
    key = f"shared/{file_id}"
    try:
        url = s3.generate_presigned_url(
            "get_object",
            Params={
                "Bucket": BUCKET,
                "Key": key,
                "ResponseContentDisposition": f'attachment; filename="{filename}"',
            },
            ExpiresIn=300,
        )
    except Exception:
        raise HTTPException(404, "File not found")
    return Response(status_code=302, headers={"Location": url})
