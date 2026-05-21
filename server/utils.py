"""通用工具函数"""


def make_resp(code=200, data=None, msg=""):
    """构造统一格式的响应字典"""
    return {"code": code, "data": data, "msg": msg}
