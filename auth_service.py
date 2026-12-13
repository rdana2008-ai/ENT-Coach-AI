import secrets
import hashlib
from datetime import datetime, timedelta, timezone
from cloud_db import supabase

def hash_code(code):
    return hashlib.sha256(
        code.encode("utf-8")
    ).hexdigest()


def create_login_code(user_id):
    code = secrets.token_hex(8).upper()

    now = datetime.now(timezone.utc)
    expires = now + timedelta(minutes=5)

    supabase.table("login_codes").upsert({
        "user_id": int(user_id),
        "code_hash": hash_code(code),
        "created_at": now.isoformat(),
        "expires_at": expires.isoformat()
    }).execute()

    return code


def verify_login_code(code):
    code = code.strip().upper()

    if len(code) != 16:
        return None

    now = datetime.now(timezone.utc)

    response = (
        supabase.table("login_codes")
        .delete()
        .eq("code_hash", hash_code(code))
        .gt("expires_at", now.isoformat())
        .execute()
    )

    if not response.data:
        return None

    return int(response.data[0]["user_id"])