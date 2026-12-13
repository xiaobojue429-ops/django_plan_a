"""请求耗时统计中间件：统计每个请求的处理耗时。

- 通过响应头 X-Request-Duration-Ms 回传，方便前端/网关观察。
"""
import logging
import time

logger = logging.getLogger("request.timing")


class RequestTimingMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        start = time.perf_counter()

        response = self.get_response(request)               # 把请求给到下游处理

        duration_ms = (time.perf_counter() - start) * 1000
        
        # 回传耗时到响应头
        response["X-Request-Duration-Ms"] = f"{duration_ms:.2f}"

        logger.info(
            "method=%s path=%s status=%d duration_ms=%.2f",
            request.method,
            request.path,
            response.status_code,
            duration_ms,
        )
        return response
