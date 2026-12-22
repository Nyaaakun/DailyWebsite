from fastapi import APIRouter, Depends

from app.alerts import service
from app.auth.deps import require_admin
from app.inputs import InputModel

router = APIRouter(prefix="/api/admin/alerts", tags=["alerts"], dependencies=[Depends(require_admin)])


class TestAlertIn(InputModel):
    level: str = "warning"


@router.post("/test")
def send_test(body: TestAlertIn):
    level = body.level if body.level in service.LEVELS else "warning"
    sent = service.report(level, "測試警報", detail="這是從管理頁送出的測試警報，不代表網站有問題。",
                          throttle=False, auto_maintenance=False)
    return {"sent": sent}
