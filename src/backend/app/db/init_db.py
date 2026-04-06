from __future__ import annotations

from sqlalchemy import delete, select, text

from app.core.config import get_settings
from app.core.security import password_to_hash
from app.db.base import Base
from app.db.session import create_session, engine
from app.models import Plate, Record, Setting, User

DEFAULT_SETTINGS = [
    {"key": "total_spots", "value": "100", "description": "车位总数"},
    {"key": "monthly_rate", "value": "200", "description": "月租收费标准（元/月）"},
    {"key": "temp_first_hour_rate", "value": "5", "description": "临时首小时费率（元）"},
    {"key": "temp_addon_hour_rate", "value": "3", "description": "临时后续每小时费率（元）"},
    {"key": "free_duration_minutes", "value": "15", "description": "免费时长（分钟）"},
]


def init_database() -> None:
    # 开发阶段说明：
    # create_all 只会创建不存在的表，不会修改已有表结构。
    # 如果修改了已有表的字段（如 plate 表移除 vehicle_type、monthly_start，新增 parking_spot），
    # 需要手动执行 ALTER TABLE 或删除数据库文件重建。
    Base.metadata.create_all(bind=engine)
    with create_session() as db:
        # 迁移：为已有 user 表补 status 列
        try:
            db.execute(text("ALTER TABLE \"user\" ADD COLUMN status VARCHAR(16) NOT NULL DEFAULT 'active'"))
            db.commit()
        except Exception:
            db.rollback()
        user = db.execute(select(User).where(User.username == "admin")).scalar_one_or_none()
        if user is None:
            db.add(
                User(
                    username="admin",
                    password_hash=password_to_hash(get_settings().admin_default_password),
                    role="admin",
                    force_change_password=False,
                )
            )

        existing_keys = {
            item[0]
            for item in db.execute(select(Setting.key)).all()
        }
        for default in DEFAULT_SETTINGS:
            if default["key"] in existing_keys:
                continue
            db.add(Setting(**default))

        db.commit()


def reset_database() -> None:
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    init_database()


def clear_business_data() -> None:
    with create_session() as db:
        db.execute(delete(Record))
        db.execute(delete(Plate))
        db.execute(delete(User))
        db.execute(delete(Setting))
        db.commit()
    init_database()
