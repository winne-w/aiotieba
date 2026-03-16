import yarl

from ...const import APP_BASE_HOST, MAIN_VERSION
from ...core import HttpCore
from ...exception import BoolResponse, TiebaServerError
from ...helper import parse_json


def parse_body(body: bytes) -> None:
    res_json = parse_json(body)
    if code := int(res_json.get("error_code", 0) or 0):
        raise TiebaServerError(code, str(res_json.get("error_msg", "") or ""))


async def request(
    http_core: HttpCore,
    fname: str,
    fid: int,
    title: str,
    content: str,
    show_name: str,
    *,
    is_private: bool = False,
) -> BoolResponse:
    data = [
        ("BDUSS", http_core.account.BDUSS),
        ("_client_version", MAIN_VERSION),
        ("fid", fid),
        ("kw", fname),
        ("title", title),
        ("content", content),
        ("is_hide", int(is_private)),
        ("is_ntitle", int(not bool(title))),
        ("is_feedback", 0),
        ("reply_uid", "null"),
        ("takephoto_num", 0),
        ("z_id", http_core.account.z_id),
        ("name_show", show_name),
        ("entrance_type", 1),
        ("vcode_tag", 12),
        ("new_vcode", 1),
        ("anonymous", 1),
        ("call_from", 2),
        ("can_no_forum", 0),
        ("tbs", http_core.account.tbs),
    ]
    if http_core.account.STOKEN:
        data.append(("stoken", http_core.account.STOKEN))

    request = http_core.pack_form_request(
        yarl.URL.build(scheme="http", host=APP_BASE_HOST, path="/c/c/thread/add"),
        data,
    )

    body = await http_core.net_core.send_request(request, read_bufsize=2 * 1024)
    parse_body(body)

    return BoolResponse()
