"""表格导出与文件上传。"""

import secrets
from collections.abc import Iterable, Sequence
from io import BytesIO
from pathlib import Path
from urllib.parse import quote

from fastapi import HTTPException, UploadFile
from fastapi.responses import Response
from openpyxl import Workbook

from app.config import settings

_MAX_IMAGE_BYTES = 5 * 1024 * 1024


def _sniff_image_ext(content: bytes) -> str | None:
    """根据文件头识别图片类型，返回扩展名；不是支持的图片时返回 None。"""
    if content.startswith(b"\xff\xd8\xff"):
        return ".jpg"
    if content.startswith(b"\x89PNG\r\n\x1a\n"):
        return ".png"
    if content[:6] in (b"GIF87a", b"GIF89a"):
        return ".gif"
    if content[:4] == b"RIFF" and content[8:12] == b"WEBP":
        return ".webp"
    return None


def xlsx_response(filename: str, headers: Sequence[str], rows: Iterable[Sequence]) -> Response:
    """把表头和数据行生成 xlsx 文件下载响应。

    参数:
        filename: 下载文件名（不含扩展名，可含中文）
        headers: 表头
        rows: 数据行
    """
    workbook = Workbook()
    sheet = workbook.active
    sheet.append(list(headers))
    for row in rows:
        sheet.append(list(row))
    for index, header in enumerate(headers):
        sheet.column_dimensions[sheet.cell(1, index + 1).column_letter].width = max(12, len(str(header)) * 2 + 6)
    buffer = BytesIO()
    workbook.save(buffer)
    return Response(
        buffer.getvalue(),
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": f"attachment; filename*=UTF-8''{quote(filename)}.xlsx"},
    )


def save_image(file: UploadFile) -> str:
    """保存上传的图片，返回可访问的相对地址（/uploads/xxx）。

    抛出:
        HTTPException(400): 文件类型不支持或超过 5MB
    """
    content = file.file.read(_MAX_IMAGE_BYTES + 1)
    if len(content) > _MAX_IMAGE_BYTES:
        raise HTTPException(400, "图片不能超过 5MB")
    # 按文件头判断真实类型：小程序的临时文件可能没有扩展名，也避免伪造扩展名
    ext = _sniff_image_ext(content)
    if ext is None:
        raise HTTPException(400, "仅支持 jpg、png、webp、gif 图片")
    upload_dir = Path(settings.upload_dir)
    upload_dir.mkdir(parents=True, exist_ok=True)
    name = secrets.token_hex(16) + ext
    (upload_dir / name).write_bytes(content)
    return f"/uploads/{name}"
