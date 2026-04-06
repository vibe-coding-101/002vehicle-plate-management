from app.models.admin import Admin  # noqa: F401 - 保留兼容
from app.models.plate import Plate
from app.models.record import Record
from app.models.setting import Setting
from app.models.user import User

__all__ = ["Admin", "Plate", "Record", "Setting", "User"]
