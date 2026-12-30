"""业务异常。"""


class BusinessError(Exception):
    """可直接展示给用户的业务错误，由 main.py 统一转成 400 响应。"""

    def __init__(self, message: str) -> None:
        super().__init__(message)
        self.message = message
