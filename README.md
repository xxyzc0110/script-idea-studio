# 剧本思路工坊（剧本思路开发小程序）

结合已有小说 / 剧本做结构拆解与重构，推演下一步可能发生的情节，并把选定的走向锁定为剧本事件点；同时沉淀人物五维卡、场景要素卡、道具卡与专业摄影分镜，支持按画风生成提示词并导出设定文档与分镜表。

> 面向创作者与开发团队的 MVP：**uni-app（Vue 3 + TypeScript）前端** + **FastAPI + SQLAlchemy 后端**。H5 与微信小程序共用同一套页面，后端默认零密钥可运行（本地规则引擎），配置大模型密钥后自动切换为 LLM 增强。

## 功能

| 模块 | 说明 |
| --- | --- |
| 项目 | 剧集数 / 单集时长 / 故事类型 / 画风 / 新颖度 / 简介，项目列表与快照版本 |
| 素材 | 上传 txt / md / docx / pdf（≤20MB）或粘贴文本；**结构拆解**为章节 + 9 类功能位事件点，并自动入库人物 / 场景 / 道具 |
| 导入原稿 | 首页「导入原稿并自动分析」：上传小说 / 剧本原稿（H5 选文件、小程序从微信聊天记录选文件）或粘贴正文，自动创建项目并完成结构拆解 |
| 重构 | 结构复用 / 冲突替换 / 关系重排三种模式，输出新标题、logline、大纲与事件点 |
| 剧本树 | 按章节展示事件点：功能位、触发事件、冲突升级、人物动机、代价、后续影响、伏笔动作、风险、评分；可编辑、手写新增、回退归档 |
| 走向推演 | 输入核心冲突、限定条件、补充上下文、新颖度与候选数；生成多条候选走向（含评分与风险），**选定后才锁定为事件点**，其余保持"未选中"；锁定事件点的同时生成该事件点正文（至少 400 字，可重新生成），剧本树可展开查看；回退后下游推演节点标记"待重算" |
| 人物卡 | 形容描述、神态、肢体、体感、心里感受 + 角色定位、人物弧光、关系网（含信息差）、状态快照 |
| 场景卡 | 空间尺度、时间与天气、光源、材质与陈设、声音、气味与温度、色彩基调、可拍性提示；支持场景变体与场景库 |
| 道具卡 | 外观、材质尺度、功能用途、叙事角色（线索/信物/武器/干扰项）、首次出场、状态变化、关联人物 |
| 分镜 | 按场景生成 3–12 个专业分镜：景别、机位角度、运镜、焦段、景深、光线、构图、画面描述、对白、音效、正向/负向提示词；可逐条编辑与复制 |
| 导出 | 项目 JSON、设定文档 `.docx`、分镜表 `.xlsx`；版本快照保存与查看 |
| 画风 | 6 种预设：写实电影感 / 日系动画 / 国漫厚涂 / 水墨写意 / 赛博霓虹 / 复古胶片，提示词自动带上画风参数 |
| 随机配对提示词 | 场景空镜 × 人物六视图随机配对，生成可直接用于 AI 文生图工具的场景 / 人物 / 配对画面三组详细提示词，含负面词；支持只换场景、只换人物、按种子复现 |
| 模板组 | 可添加自定义场景组与人物组，参与随机配对；添加时可「选择文档并识别提示词」：导入 txt / md / docx / pdf（H5 选文件、小程序从微信聊天记录选文件），自动提取全文并识别候选提示词段落，点选某段填入表单后保存 |

设计取舍：候选推演结果**不会自动污染**正式剧本树；所有"可能发生"的走向都需要作者显式选择。素材仅用于本项目的结构拆解，请注意素材版权与授权（重构结果会带版权提示）。

## 目录结构

```
script-idea-studio/
├─ backend/
│  ├─ app/
│  │  ├─ main.py            # FastAPI 入口、CORS、启动种子数据
│  │  ├─ config.py          # 环境变量（LLM / 数据库 / DEMO 种子）
│  │  ├─ database.py        # SQLAlchemy engine / Session
│  │  ├─ models.py          # Project, Material, Chapter, Beat, Prediction, Character, Scene, Prop, Shot, Version
│  │  ├─ schemas.py         # Pydantic 请求/响应模型
│  │  ├─ seed.py            # 演示项目"雾港来信"
│  │  ├─ routers/           # projects / materials / generation / exports
│  │  └─ services/          # local_engine（本地规则引擎）、llm（OpenAI 兼容）、snapshot
│  ├─ requirements.txt
│  ├─ .env.example
│  └─ _smoke.py             # 接口冒烟脚本（httpx，需后端已启动）
├─ frontend/
│  ├─ src/
│  │  ├─ api/               # http.ts 请求封装、constants.ts 常量
│  │  ├─ components/        # TreeTab / PredictTab / MaterialTab / CharacterTab / SceneTab / PropTab / ShotTab / ExportTab / SheetModal
│  │  ├─ pages/index/       # 项目列表与新建
│  │  ├─ pages/project/     # 项目工作台（8 个 Tab）
│  │  ├─ utils/download.ts
│  │  ├─ pages.json / manifest.json / App.vue / main.ts
│  ├─ vite.config.ts        # 开发代理 /api → 127.0.0.1:8010
│  └─ package.json
├─ docker-compose.yml
└─ README.md
```

## 本地运行

前置：Python 3.10+、Node.js 18+（推荐 20 / 24）。

### 1. 后端

```powershell
cd backend
python -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt
.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8010 --app-dir .
```

- 接口文档：http://127.0.0.1:8010/docs
- 首次启动会生成演示项目（`SEED_DEMO=0` 可关闭）
- 冒烟测试：`backend\.venv\Scripts\python.exe _smoke.py`

不配置任何密钥时使用**本地规则引擎**（拆解、推演、人物/场景/道具/分镜生成都能跑通）；配置如下环境变量后自动使用大模型（OpenAI 兼容接口，DeepSeek 亦兼容）：

```ini
LLM_API_KEY=sk-xxxx
LLM_BASE_URL=https://api.deepseek.com/v1
LLM_MODEL=deepseek-chat
```

### 2. 前端（H5）

```powershell
cd frontend
npm install
npm run dev:h5
```

浏览器打开终端输出的本地地址（默认 http://localhost:5173），`/api` 由 Vite 代理到 `127.0.0.1:8010`。项目使用 hash 路由（`./#/...`），部署到任意静态目录无需额外路由配置。

### 3. 微信小程序

```powershell
cd frontend
npm run build:mp-weixin
```

用微信开发者工具导入 `frontend/dist/build/mp-weixin`，在 `src/manifest.json` 中把 `mp-weixin.appid` 换成自己的 AppID，并在 `frontend/.env`（或构建环境变量）设置 `VITE_API_BASE=https://你的后端地址`（小程序要求 HTTPS 合法域名）。小程序端素材导入：点击「上传文件」会调用 `uni.chooseMessageFile` 从微信聊天记录选择 txt / md / docx / pdf 文件上传（`POST /api/projects/{id}/materials/upload`）；也可随时「粘贴文本」；导出会调用 `uni.downloadFile` 打开文档。

## Docker 一键启动

```powershell
docker compose up -d --build
```

- 前端：http://localhost:8080
- 后端：http://localhost:8010/docs
- 数据持久化在卷 `studio-data`（`/data/app.db`）

## 主要接口

| 方法 | 路径 | 说明 |
| --- | --- | --- |
| GET | `/api/health` | 健康检查，返回是否启用大模型 |
| GET/POST | `/api/projects` | 项目列表 / 创建 |
| GET/PATCH/DELETE | `/api/projects/{pid}` | 项目详情（含 counts）/ 更新 / 删除 |
| GET | `/api/projects/{pid}/tree` | 章节树（含各章事件点与未分章事件点） |
| GET/POST | `/api/projects/{pid}/materials` | 素材列表 / 粘贴文本创建 |
| POST | `/api/projects/{pid}/materials/upload` | 上传文件（multipart，≤20MB） |
| POST | `/api/materials/{mid}/decompose` | 结构拆解 |
| POST | `/api/materials/{mid}/reconstruct` | 重构 |
| GET/POST | `/api/projects/{pid}/predictions` | 推演记录 / 发起推演 |
| POST | `/api/predictions/{id}/choose` | 选定候选并锁定为事件点（同时生成正文，重复调用为幂等重新生成） |
| POST | `/api/beats/{bid}/write_body` | 为事件点重新生成正文（至少 400 字） |
| GET/POST | `/api/projects/{pid}/beats` | 事件点列表 / 手动新增 |
| PATCH/DELETE | `/api/beats/{bid}` | 编辑 / 删除事件点 |
| POST | `/api/beats/{bid}/revert` | 回退并归档，下游标记待重算 |
| GET/POST/PATCH/DELETE | `/api/projects/{pid}/characters` 等 | 人物 / 场景 / 道具 / 分镜 CRUD 与 `/generate` |
| POST | `/api/projects/{pid}/shots/generate` | 按场景生成分镜（会替换该场景旧分镜） |
| GET | `/api/projects/{pid}/export/{project,settings,storyboard}` | 导出 JSON / docx / xlsx |
| GET/POST/GET | `/api/projects/{pid}/versions`、`/api/versions/{vid}` | 版本快照 |
| GET | `/api/prompt/random`、`/api/prompt/options` | 随机生成场景 × 人物 × 配对画面提示词 / 可选模板列表 |
| GET/POST/DELETE | `/api/prompt/groups`、`/api/prompt/groups/{id}` | 自定义提示词模板组列表 / 新增 / 删除 |
| POST | `/api/prompt/extract` | 上传文档（multipart，≤20MB）提取文字并识别候选提示词段落 |

## 后续可迭代方向

- 账号体系与多人协作；大模型流式输出与成本统计
- 事件点依赖图（父节点/子节点）可视化，真正的"分支树"
- 素材 RAG 检索、章节→分镜自动批量生成、提示词模板分享市场
- 图片/视频生成 API 直连（当前只产出提示词）
- 审核与版权相似度检测增强
