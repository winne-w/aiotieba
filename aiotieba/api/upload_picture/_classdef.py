from __future__ import annotations

import dataclasses as dcs
from typing import TYPE_CHECKING

from ...exception import TbErrorExt

if TYPE_CHECKING:
    from collections.abc import Mapping


@dcs.dataclass
class PicInfoItem(TbErrorExt):
    width: int = 0
    height: int = 0
    type_: str = ""
    pic_url: str = ""

    @staticmethod
    def from_tbdata(data_map: Mapping) -> PicInfoItem:
        return PicInfoItem(
            int(data_map.get("width", 0) or 0),
            int(data_map.get("height", 0) or 0),
            str(data_map.get("type", "") or ""),
            str(data_map.get("picUrl", "") or ""),
        )


@dcs.dataclass
class PicInfo(TbErrorExt):
    origin_pic: PicInfoItem = dcs.field(default_factory=PicInfoItem)
    big_pic: PicInfoItem = dcs.field(default_factory=PicInfoItem)
    small_pic: PicInfoItem = dcs.field(default_factory=PicInfoItem)

    @staticmethod
    def from_tbdata(data_map: Mapping) -> PicInfo:
        return PicInfo(
            PicInfoItem.from_tbdata(data_map.get("originPic", {})),
            PicInfoItem.from_tbdata(data_map.get("bigPic", {})),
            PicInfoItem.from_tbdata(data_map.get("smallPic", {})),
        )


@dcs.dataclass
class UploadPictureResult(TbErrorExt):
    resource_id: str = ""
    chunk_no: int = 0
    pic_id: str = ""
    pic_info: PicInfo = dcs.field(default_factory=PicInfo)

    @staticmethod
    def from_tbdata(data_map: Mapping) -> UploadPictureResult:
        return UploadPictureResult(
            str(data_map.get("resourceId", "") or ""),
            int(data_map.get("chunkNo", 0) or 0),
            str(data_map.get("picId", "") or ""),
            PicInfo.from_tbdata(data_map.get("picInfo", {})),
        )
