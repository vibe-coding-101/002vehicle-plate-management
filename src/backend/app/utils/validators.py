from __future__ import annotations

import re

# 普通车牌: 京A12345  (省份汉字 + 字母 + 5位字母/数字)
# 新能源车牌: 京AD12345 (省份汉字 + 字母 + 6位字母/数字)
_PLATE_PATTERN = re.compile(
    r"^[京津沪渝冀豫云辽黑湘皖鲁新苏浙赣鄂桂甘晋蒙陕吉闽贵粤川青藏琼宁]"
    r"[A-Z]"
    r"[A-Z0-9]{5,6}$"
)


def validate_plate_number(plate: str) -> str:
    """校验并返回标准化后的车牌号（大写去首尾空格），不合法则抛 ValueError。"""
    trimmed = plate.strip().upper()
    if not trimmed:
        raise ValueError("车牌号不能为空")
    if not _PLATE_PATTERN.match(trimmed):
        raise ValueError("车牌号格式不正确，示例：京A12345")
    return trimmed
