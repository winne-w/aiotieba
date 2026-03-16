from pathlib import Path

from aiotieba.api.upload_picture import UploadPictureResult, read_image_size
from aiotieba.api.upload_picture._classdef import PicInfo, PicInfoItem
from aiotieba.client import _append_image_tags


def test_append_image_tags():
    result = UploadPictureResult(
        pic_id="12345",
        pic_info=PicInfo(origin_pic=PicInfoItem(width=640, height=480)),
    )

    content = _append_image_tags("hello", [result])

    assert content == "hello\n#(pic,12345,640,480)"


def test_read_image_size_png(tmp_path: Path):
    png = (
        b"\x89PNG\r\n\x1a\n"
        b"\x00\x00\x00\rIHDR"
        b"\x00\x00\x00\x02"
        b"\x00\x00\x00\x03"
        b"\x08\x02\x00\x00\x00"
        b"\x12\x16\xf1\x4d"
    )
    path = tmp_path / "small.png"
    path.write_bytes(png)

    assert read_image_size(str(path)) == (2, 3)
