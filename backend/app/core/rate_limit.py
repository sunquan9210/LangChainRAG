# -*- coding: utf-8 -*-
"""
简单 IP 限流工具：防止登录接口被脚本暴力破解。

大白话解释：
- 登录接口如果没有任何限制，坏人可以用脚本一秒试几百个密码（暴力破解）。
- 这里用"滑动窗口"思路：同一个 IP 在一分钟内最多允许尝试 N 次，
  超过就拒绝，等窗口过去才能再试。纯内存实现，毕设规模够用。
"""
import threading
import time
from collections import defaultdict, deque

from app.core.config import settings


class SlidingWindowRateLimiter:
    """基于滑动窗口的内存限流器。"""

    def __init__(self, max_attempts: int = 5, window_seconds: int = 60):
        # 窗口内最大尝试次数
        self.max_attempts = max_attempts
        # 时间窗口长度（秒）
        self.window_seconds = window_seconds
        # 记录每个 key 的尝试时间戳（用双端队列，方便清除过期记录）
        self._records: dict[str, deque[float]] = defaultdict(deque)
        self._lock = threading.Lock()

    def is_allowed(self, key: str) -> bool:
        """判断该 key 当前是否允许继续尝试（记录本次尝试并返回是否放行）。

        大白话解释：
        - 调用一次 = 记录一次尝试时间。
        - 如果窗口内的尝试次数没超上限 → 放行（返回 True）。
        - 如果超了 → 拒绝（返回 False）。
        - 测试环境（TESTING=1）直接放行，避免测试因限流误判失败。
        """
        import os

        if os.environ.get("TESTING") == "1":
            return True
        # 配置开关：压测时关闭限流（否则同 IP 限流会干扰并发结果）
        if not settings.rate_limit_enabled:
            return True

        now = time.time()
        with self._lock:
            records = self._records[key]
            # 清理窗口外（太早）的记录
            while records and now - records[0] > self.window_seconds:
                records.popleft()
            if len(records) >= self.max_attempts:
                return False
            records.append(now)
            return True


# 全局单例：登录限流（同一 IP 每分钟最多 5 次登录尝试）
login_limiter = SlidingWindowRateLimiter(max_attempts=5, window_seconds=60)
# 注册限流（同一 IP 每分钟最多 10 次注册）
register_limiter = SlidingWindowRateLimiter(max_attempts=10, window_seconds=60)
