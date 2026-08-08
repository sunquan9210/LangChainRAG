# 压力测试使用说明

模拟 100 个用户同时使用问答系统，验证系统并发承载能力。

## 原理（大白话）

压力测试 = 让一堆"虚拟用户"同时操作系统，看它会不会卡、会不会崩。
Locust 负责扮演这些虚拟用户，你可以在网页上实时看到系统表现。

## 准备工作

### 1. 启动后端（Mock 模式，不花钱调外部 API）

Mock 模式 = 用本地假模型代替 DeepSeek/智谱，压测的是系统自身能力，零成本。

```bash
# 在 backend/.env 里加两行：
MOCK_EXTERNAL_API=true
RATE_LIMIT_ENABLED=false

# 启动后端
cd backend
.venv\Scripts\python.exe run.py
```

> ⚠️ 压测完记得把 `.env` 里这两行改回来（或删除），恢复真实模式。

### 2. 安装 Locust

```bash
cd stress_test
pip install -r requirements.txt
```

### 3. 预创建 100 个测试用户

```bash
# 确保知识库里有测试文档（管理员上传过即可）
cd stress_test
python seed_users.py
```

会创建 `user_001` ~ `user_100`（密码统一 `test123`），并为每个用户预建会话。

## 启动压测

```bash
locust -f stress_test/locustfile.py
```

然后浏览器打开 **http://localhost:8089**，配置：

| 配置项 | 建议值 |
|---|---|
| Number of users（并发用户数） | **100** |
| Spawn rate（每秒启动用户数） | **5**（约 20 秒爬满 100） |
| Host（目标地址） | `http://localhost:8000` |

点"Start swarming"开始压测，运行 **120 秒**后停止。

## 看哪些指标

| 指标 | 含义 | 理想值 |
|---|---|---|
| **Requests/s (RPS)** | 每秒处理请求数 | ≥ 20 |
| **Response Time P50/P95** | 一半/95% 请求耗时 | P50 < 300ms，P95 < 1s |
| **Failures** | 失败请求数 | 0 或极少 |
| **TTFB（首token延迟）** | 提问后多久开始输出 | < 500ms |

压测完在页面点 "Download data" 导出 CSV，或用 `--csv=report` 参数自动保存。

## 常见问题

- **登录全部失败？** 可能用户没预建，先跑 `seed_users.py`；或限流没关。
- **全是 429？** 限流没关，检查 `.env` 里 `RATE_LIMIT_ENABLED=false`。
- **数据库锁冲突？** SQLite 并发写能力有限，若大量报错说明到了数据库瓶颈，这正是压测要发现的问题。

## 论文素材

压测结果可整理成：
- 并发用户数 vs 响应时间曲线
- RPS 吞吐量曲线
- 与真实模式（调 API）的对比分析
