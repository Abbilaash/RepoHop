from fastapi import APIRouter
from auth.service import verify_token

router = APIRouter()

@router.get("/users")
def users():
    return verify_token("x")
