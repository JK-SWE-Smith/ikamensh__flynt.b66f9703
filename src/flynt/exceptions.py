class FlyntException(BaseException):
    pass


class ConversionRefused(FlyntException):
    pass


class StringEmbeddingTooDeep(FlyntException):
    pass
