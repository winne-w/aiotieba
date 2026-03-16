from __future__ import annotations

import hashlib
import os
import struct

import aiohttp
import yarl

from ...const import APP_BASE_HOST
from ...core import HttpCore
from ...exception import TiebaServerError, TiebaValueError
from ...helper import parse_json
from ._classdef import UploadPictureResult

DEFAULT_CHUNK_SIZE = 512000
IMAGE_MAX_SIZE = 5 * 1024 * 1024
ORIGIN_IMAGE_MAX_SIZE = 10 * 1024 * 1024


def parse_body(body: bytes) -> UploadPictureResult:
    res_json = parse_json(body)

    if code := int(res_json.get("error_code", 0) or 0):
        raise TiebaServerError(code, str(res_json.get("error_msg", "") or ""))

    return UploadPictureResult.from_tbdata(res_json)


def read_image_size(path: str) -> tuple[int, int]:
    with open(path, "rb") as fh:
        head = fh.read(32)

        if head.startswith(b"\x89PNG\r\n\x1a\n"):
            return struct.unpack(">II", head[16:24])

        if head[:6] in (b"GIF87a", b"GIF89a"):
            return struct.unpack("<HH", head[6:10])

        if head.startswith(b"BM"):
            return struct.unpack("<II", head[18:26])

        if head.startswith(b"RIFF") and head[8:12] == b"WEBP":
            kind = head[12:16]
            if kind == b"VP8X":
                width_minus_1 = int.from_bytes(head[24:27], "little")
                height_minus_1 = int.from_bytes(head[27:30], "little")
                return width_minus_1 + 1, height_minus_1 + 1
            if kind == b"VP8L":
                bits = int.from_bytes(head[21:25], "little")
                return (bits & 0x3FFF) + 1, ((bits >> 14) & 0x3FFF) + 1

        if head.startswith(b"\xff\xd8"):
            with open(path, "rb") as jpeg:
                jpeg.read(2)
                while True:
                    marker_prefix = jpeg.read(1)
                    if not marker_prefix:
                        break
                    if marker_prefix != b"\xff":
                        continue

                    marker = jpeg.read(1)
                    while marker == b"\xff":
                        marker = jpeg.read(1)

                    if marker in {b"\xc0", b"\xc1", b"\xc2", b"\xc3", b"\xc5", b"\xc6", b"\xc7", b"\xc9", b"\xca", b"\xcb"}:
                        jpeg.read(3)
                        height, width = struct.unpack(">HH", jpeg.read(4))
                        return width, height

                    if marker in {b"\xd8", b"\xd9"}:
                        continue

                    block_len = struct.unpack(">H", jpeg.read(2))[0]
                    jpeg.seek(block_len - 2, os.SEEK_CUR)

    raise TiebaValueError(f"Unsupported image format: {path}")


def _build_writer(
    fname: str,
    chunk_bytes: bytes,
    width: int,
    height: int,
    file_size: int,
    chunk_no: int,
    is_finish: bool,
    resource_id: str,
    is_origin_image: bool,
) -> aiohttp.MultipartWriter:
    writer = aiohttp.MultipartWriter("form-data")

    def _append_field(name: str, value: str) -> None:
        part = writer.append(value)
        part.set_content_disposition("form-data", name=name)

    _append_field("alt", "json")
    _append_field("chunkNo", str(chunk_no))
    if fname:
        _append_field("forum_name", fname)
    _append_field("groupId", "1")
    _append_field("height", str(height))
    _append_field("isFinish", "1" if is_finish else "0")
    _append_field("is_bjh", "0")
    _append_field("pic_water_type", "2")
    _append_field("resourceId", resource_id)
    _append_field("saveOrigin", "1" if is_origin_image else "0")
    _append_field("size", str(file_size))
    if fname:
        _append_field("small_flow_fname", fname)
    _append_field("width", str(width))

    chunk_part = writer.append(chunk_bytes)
    chunk_part.headers[aiohttp.hdrs.CONTENT_TYPE] = "application/octet-stream"
    chunk_part.set_content_disposition("form-data", name="chunk", filename="file")

    return writer


async def request(
    http_core: HttpCore,
    fname: str,
    image_path: str,
    *,
    is_origin_image: bool = False,
    chunk_size: int = DEFAULT_CHUNK_SIZE,
) -> UploadPictureResult:
    file_size = os.path.getsize(image_path)
    max_size = ORIGIN_IMAGE_MAX_SIZE if is_origin_image else IMAGE_MAX_SIZE
    if file_size > max_size:
        raise TiebaValueError(f"Image is too large: {image_path}")

    width, height = read_image_size(image_path)
    with open(image_path, "rb") as fh:
        file_bytes = fh.read()

    resource_id = hashlib.md5(file_bytes).hexdigest() + str(chunk_size)
    total_chunk_num = (file_size + chunk_size - 1) // chunk_size
    last_result = UploadPictureResult()

    headers = dict(http_core.app.headers)
    headers[aiohttp.hdrs.COOKIE] = f"ka=open;BDUSS={http_core.account.BDUSS}"

    url = yarl.URL.build(scheme="http", host=APP_BASE_HOST, path="/c/s/uploadPicture")

    for chunk_index in range(total_chunk_num):
        start = chunk_index * chunk_size
        end = min(start + chunk_size, file_size)
        writer = _build_writer(
            fname,
            file_bytes[start:end],
            width,
            height,
            file_size,
            chunk_index + 1,
            chunk_index + 1 == total_chunk_num,
            resource_id,
            is_origin_image,
        )
        request = aiohttp.ClientRequest(
            aiohttp.hdrs.METH_POST,
            url,
            headers=headers,
            data=writer,
            proxy=http_core.net_core.proxy.url,
            proxy_auth=http_core.net_core.proxy.auth,
            ssl=False,
        )
        body = await http_core.net_core.send_request(request, read_bufsize=32 * 1024)
        last_result = parse_body(body)

    return last_result
