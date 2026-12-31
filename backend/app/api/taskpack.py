"""Task pack endpoint: lets anyone (later, the phone app) see the active pack."""
from fastapi import APIRouter, Depends

from app.api.deps import get_taskpack
from app.taskpack.models import TaskPack

router = APIRouter(prefix="/taskpack", tags=["task pack"])


@router.get("", response_model=TaskPack)
def read_taskpack(taskpack: TaskPack = Depends(get_taskpack)) -> TaskPack:
    """The checklist, rules and warnings the server is using right now."""
    return taskpack