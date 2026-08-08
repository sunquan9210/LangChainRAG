# 🛒 电商知识库问答系统（LangChain RAG）

基于 **LangChain + FastAPI + Vue3** 的 RAG 企业级知识库问答系统毕设项目。
用户通过浏览器向 AI 提问商品相关问题（如"这款手机支持快充吗"），系统从商品知识库中检索相关资料，让大模型基于资料回答，并在回答中可视化展示引用了哪些知识库片段。

## ✨ 功能特性

- **知识库管理（管理员专属）**：上传 PDF/Word/Markdown/TXT → 自动解析切片 → 向量化入库 → 管理文档与切片
- **RAG 智能问答**：混合检索（向量 + 关键词）+ 流式回答 + 引用溯源卡片
- **多用户多会话**：每用户独立会话，历史记录持久化，随时找回
- **账号系统**：注册 / 登录 / 修改密码，JWT 认证，密码 bcrypt 加密
- **权限控制**：管理员 admin/123456 专属知识库管理，普通用户只能问答，防越权
- **企业级优化**：SSE 流式输出、异步线程池、批量向量化、RRF 混合检索、SQLite WAL、全接口分页、GZip 压缩

## 🏗️ 技术架构

```
浏览器 (Vue3 + Element Plus)
   │  axios / fetch(SSE)
   ▼
FastAPI 后端（routers → services → repositories + vector）
   ├─ SQLite (SQLAlchemy)     用户/会话/消息/文档/切片
   ├─ Chroma (向量库)         切片向量 + 相似度检索
   ├─ SiliconFlow bge-m3      中文向量化
   ├─ DeepSeek                流式回答
   └─ 本地磁盘                uploads/、data/
```

### RAG 流水线（核心）

```
用户提问
  → 混合检索：Chroma 向量检索 + jieba BM25 关键词检索 → RRF 融合
  → 组装：SystemPrompt(要求标注[n]引用) + 历史消息 + 参考资料 + 问题
  → DeepSeek 流式生成
  → 引用解析：正则提取 [n] → 关联知识库片段 → SSE 下发引用数据
  → 落库 + 前端渲染角标 + 引用卡片
```

## 🚀 快速开始

### 环境要求
- Python 3.11+（实测 3.13 可用）
- Node.js 18+

### 1. 配置 API 密钥
系统需要两个云端服务（都支持中文，注册即可用）：
1. **DeepSeek**（对话模型）→ https://platform.deepseek.com 注册，充值后获取 API Key
2. **硅基流动 SiliconFlow**（向量化 bge-m3，有免费额度）→ https://cloud.siliconflow.cn 注册获取 API Key

```bash
cd backend
cp .env.example .env     # 然后编辑 .env，填入两个 API Key
```

### 2. 启动后端

```bash
cd backend
python -m venv .venv                       # 创建虚拟环境（一次）
.\.venv\Scripts\activate                   # Windows 激活
pip install -r requirements.txt            # 安装依赖（一次）
python run.py                              # 启动，默认端口 8000
```

### 3. 启动前端

```bash
cd frontend
npm install                                # 安装依赖（一次）
npm run dev                                # 启动开发服务器，端口 5173
```

### 4. 使用
- 浏览器打开 **http://localhost:5173**
- 管理员登录：**admin / 123456** → 进"知识库管理"上传商品资料
- 普通用户：注册新账号登录 → 开始问答

## 🔒 默认账号

| 角色 | 用户名 | 密码 | 权限 |
|------|--------|------|------|
| 管理员 | admin | 123456 | 知识库管理 + 问答 |
| 普通用户 | 自行注册 | 自行设置 | 仅问答 |

## 🧪 测试

```bash
cd backend
.\.venv\Scripts\python.exe -m pytest tests/ -v
```

## 📁 项目结构

```
backend/
├── run.py                  # 后端启动入口
├── requirements.txt        # Python 依赖
├── .env.example            # 环境变量模板
├── data/                   # 运行期数据（db/向量库/上传文件）
├── tests/                  # pytest 测试
└── app/
    ├── main.py             # FastAPI 装配
    ├── core/               # 配置/数据库/安全/异常/依赖
    ├── models/             # SQLAlchemy ORM（5张表）
    ├── schemas/            # Pydantic 校验
    ├── repositories/       # 数据访问层
    ├── services/           # 业务逻辑（认证/会话/知识库/入库/RAG）
    ├── vector/             # 向量化/Chroma/BM25/混合检索
    ├── routers/            # API 路由
    ├── utils/              # 文档解析/分块/引用溯源/工具
    └── tasks/              # 后台入库任务

frontend/
├── vite.config.js          # Vite 配置（/api 代理到后端）
└── src/
    ├── api/                # axios + SSE 流式封装
    ├── stores/             # Pinia 状态（用户/会话/聊天）
    ├── router/             # 路由 + 权限守卫
    ├── layouts/            # 聊天/管理布局
    ├── views/              # 登录/注册/聊天/知识库管理
    └── components/         # Markdown渲染/引用卡片
```

## 📚 论文素材亮点

- **RAG 架构图**：文档入库链路 + 问答链路（见上文架构图）
- **混合检索对比实验**：向量检索 vs 关键词检索 vs 混合（RRF）命中率对比
- **分块参数调优**：chunk_size / chunk_overlap 对回答质量的影响
- **企业级性能优化**：流式、异步、批量、缓存、WAL、分页等技术点
