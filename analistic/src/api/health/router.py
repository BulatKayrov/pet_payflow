from fastapi import APIRouter

router = APIRouter()

@router.get(path="/ping", status_code=200)
async def ping():
    return {"status": 200}