"""微信小程序服务端接口封装。"""

import time

import httpx

from app.config import settings
from app.core.errors import BusinessError

_API = "https://api.weixin.qq.com"
_token_cache: dict[str, float | str] = {"token": "", "expires_at": 0.0}


def code2session(code: str) -> str:
    """用 wx.login 的 code 换取 openid。

    未配置 WECHAT_APPID 时进入开发模式：直接把 code 当作 openid，仅用于本地调试。
    抛出:
        BusinessError: 微信接口返回错误
    """
    if not settings.wechat_appid:
        return f"dev_{code}"
    resp = httpx.get(
        f"{_API}/sns/jscode2session",
        params={
            "appid": settings.wechat_appid,
            "secret": settings.wechat_secret,
            "js_code": code,
            "grant_type": "authorization_code",
        },
        timeout=10,
    )
    data = resp.json()
    if "openid" not in data:
        raise BusinessError(f"微信登录失败：{data.get('errmsg', '未知错误')}")
    return data["openid"]


def _access_token() -> str:
    """获取并缓存接口调用凭据。"""
    if _token_cache["token"] and time.time() < float(_token_cache["expires_at"]):
        return str(_token_cache["token"])
    resp = httpx.get(
        f"{_API}/cgi-bin/token",
        params={"grant_type": "client_credential", "appid": settings.wechat_appid, "secret": settings.wechat_secret},
        timeout=10,
    )
    data = resp.json()
    if "access_token" not in data:
        raise BusinessError(f"获取微信凭据失败：{data.get('errmsg', '未知错误')}")
    _token_cache["token"] = data["access_token"]
    _token_cache["expires_at"] = time.time() + int(data.get("expires_in", 7200)) - 300
    return data["access_token"]


def get_phone_number(code: str) -> str:
    """用手机号快速验证组件返回的 code 换取手机号。

    抛出:
        BusinessError: 未配置微信凭据或微信接口返回错误
    """
    if not settings.wechat_appid:
        raise BusinessError("未配置微信小程序凭据，无法获取手机号")
    resp = httpx.post(
        f"{_API}/wxa/business/getuserphonenumber",
        params={"access_token": _access_token()},
        json={"code": code},
        timeout=10,
    )
    data = resp.json()
    if data.get("errcode"):
        raise BusinessError(f"获取手机号失败：{data.get('errmsg', '未知错误')}")
    return data["phone_info"]["purePhoneNumber"]
