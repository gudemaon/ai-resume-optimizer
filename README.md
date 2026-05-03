# JobFit AI - 简历岗位匹配助手

面向大学生和初级求职者的 AI 简历优化与岗位匹配系统。用户可以上传 PDF / Word 简历，或直接粘贴简历文本，再输入目标岗位 JD，系统会生成匹配评分、短板分析、关键词命中情况和可复制的简历改写建议。

不配置 API Key 时，系统会使用本地规则引擎完成演示和评分；配置 OpenAI-compatible API 后，会优先调用大模型增强简历结构化抽取和 JD 分析。

## 功能特性

- 简历解析：支持 PDF、Word、纯文本简历，提取基本信息、教育背景、技能、项目经历、实习经历和自我评价。
- JD 分析：提取岗位名称、必备技能、加分技能、学历要求、项目经验要求和关键词权重。
- 匹配评分：按技能、项目、实习、教育、表达质量计算综合匹配分。
- 短板定位：展示命中关键词、缺失关键词、主要短板和投递建议。
- 简历改写：生成项目经历改写示例、句子级优化建议和技能补强路线。
- 历史报告：保存最近分析报告，支持查看历史记录和清空历史。
- 前端体验：深色现代风格、主题切换、按钮 loading、防重复点击、Markdown / JSON 导出。

## 技术栈

- 后端：Python 3.10+、FastAPI、Pydantic
- 前端：原生 HTML / CSS / JavaScript
- 数据库：SQLite
- 文件解析：pypdf、python-docx
- AI 调用：OpenAI-compatible Chat Completions API
- 部署：Docker、Docker Compose

## 一键启动

适合想快速体验的人。无需手动创建虚拟环境，脚本会自动安装依赖、创建配置文件并启动服务。

### Windows

下载项目后，双击根目录的：

```text
start.bat
```

或在 PowerShell 里运行：

```powershell
.\start.bat
```

启动后打开：

```text
http://127.0.0.1:8000
```

### macOS / Linux

```bash
chmod +x start.sh
./start.sh
```

启动后打开：

```text
http://127.0.0.1:8000
```

不配置 API Key 也可以直接体验，系统会使用本地规则引擎。需要模型增强时，在页面右上角“设置”里填写模型、接口 URL 和 API Key，或编辑 `backend/.env`。

## 项目结构

```text
ai-resume-optimizer/
├─ backend/
│  ├─ app/
│  │  ├─ main.py                 # FastAPI 入口与 API 路由
│  │  ├─ schemas.py              # Pydantic 数据模型
│  │  ├─ database.py             # SQLite 报告存储
│  │  └─ services/
│  │     ├─ ai_client.py         # OpenAI-compatible 客户端
│  │     ├─ resume_parser.py     # PDF / Word 文本提取
│  │     ├─ resume_structurer.py # 简历结构化
│  │     ├─ jd_analyzer.py       # JD 分析
│  │     ├─ scorer.py            # 匹配评分与建议生成
│  │     └─ text_utils.py        # 文本清洗、技能识别
│  ├─ static/
│  │  ├─ index.html              # 前端页面
│  │  └─ app.js                  # 前端交互逻辑
│  ├─ data/
│  │  └─ settings.json           # 本地模型配置，运行后生成
│  ├─ .env.example               # 环境变量示例
│  ├─ Dockerfile
│  └─ requirements.txt
├─ data/
│  └─ app.db                     # SQLite 数据库，运行后生成
├─ docker-compose.yml
├─ start.bat                     # Windows 一键启动
├─ start.sh                      # macOS / Linux 一键启动
└─ README.md
```

## 本地运行

### 1. 创建环境

```bash
cd backend
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

### 2. 配置环境变量

```bash
copy .env.example .env
```

如果只是本地体验，可以不填写 API Key，系统会自动使用规则引擎。需要模型增强时，在 `.env` 中填写一种 OpenAI-compatible 服务即可。

```env
OPENAI_API_KEY=
AI_MODEL=gpt-4o-mini
AI_BASE_URL=https://api.openai.com/v1
```

也可以使用 DeepSeek、通义千问、Kimi 等兼容服务，参考 [backend/.env.example](backend/.env.example)。

### 3. 启动服务

```bash
uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

打开：

```text
http://127.0.0.1:8000
```

API 文档：

```text
http://127.0.0.1:8000/docs
```

## Docker 运行

```bash
copy backend\.env.example backend\.env
docker compose up --build
```

访问：

```text
http://127.0.0.1:8000
```

Docker Compose 会将 `backend/data` 挂载到容器内 `/app/data`，用于保存本地设置。

## 使用流程

1. 上传 PDF / Word 简历，或在左侧输入框粘贴简历正文。
2. 在右侧输入目标岗位 JD。
3. 点击“生成匹配报告”。
4. 查看匹配评分、短板分析、关键词分析和简历改写建议。
5. 可复制建议，或导出 Markdown / JSON 报告。

建议简历文本包含：

- 教育背景
- 专业技能
- 项目经历
- 实习经历或实践经历
- 自我评价

建议 JD 文本包含：

- 岗位描述
- 任职要求
- 加分项
- 学历或专业要求

## API 概览

### 健康检查

```http
GET /api/health
```

返回服务状态、当前模型、API Base URL 和 AI 是否启用。

### 获取 / 更新设置

```http
GET /api/settings
POST /api/settings
```

用于读取和保存模型、Base URL、API Key、主题设置。API Key 只返回脱敏状态。

### 上传简历文件解析

```http
POST /api/resume/parse
Content-Type: multipart/form-data
```

字段：

- `file`：`.pdf`、`.docx`、`.doc`

### 解析简历文本

```http
POST /api/resume/parse-text
Content-Type: multipart/form-data
```

字段：

- `resume_text`：简历正文

### 分析 JD

```http
POST /api/jd/analyze
Content-Type: multipart/form-data
```

字段：

- `jd_text`：岗位 JD 文本

### 生成匹配报告

```http
POST /api/analyze
Content-Type: application/json
```

请求体：

```json
{
  "resume": {},
  "jd": {}
}
```

`resume` 和 `jd` 分别使用 `/api/resume/parse-text` 和 `/api/jd/analyze` 的返回结构。

### 快速 Demo

```http
POST /api/demo
Content-Type: multipart/form-data
```

字段：

- `resume_text`
- `jd_text`

### 历史报告

```http
GET /api/reports?limit=20
GET /api/reports/{report_id}
DELETE /api/reports
```

## 评分说明

系统使用确定性规则计算总分，AI 不直接决定评分。当前权重：

- 技能匹配：40%
- 项目相关：30%
- 实习经历：15%
- 教育背景：10%
- 表达质量：5%

投递等级会结合总分和必备技能缺失情况生成，例如“推荐投递”“谨慎投递”等。

## AI 配置说明

系统支持 OpenAI-compatible Chat Completions 接口。优先级如下：

1. 页面“设置”里保存的 API Key、模型和 Base URL
2. `.env` 环境变量
3. 默认 OpenAI 配置

常用环境变量：

```env
OPENAI_API_KEY=
DEEPSEEK_API_KEY=
QWEN_API_KEY=
KIMI_API_KEY=
AI_MODEL=
AI_BASE_URL=
```

没有任何 API Key 时：

- 简历结构化使用规则解析
- JD 分析使用规则解析
- 评分和建议仍可正常生成

## 常见问题

### 1. 不配置 API Key 能用吗？

可以。系统会使用本地规则引擎完成基础解析、评分和建议生成，适合演示和开发调试。

### 2. 为什么 PDF 解析结果不完整？

PDF 文本提取依赖文件本身是否包含可复制文本。扫描版 PDF 需要 OCR，本项目当前未内置 OCR。

### 3. 为什么 `.doc` 文件解析失败？

接口允许上传 `.doc`，但实际解析能力主要依赖 `python-docx`，对 `.docx` 支持更稳定。建议优先上传 `.docx` 或粘贴纯文本。

### 4. 前端显示旧内容怎么办？

浏览器可能缓存了静态 JS。可以按 `Ctrl + F5` 强制刷新。

### 5. 历史数据保存在哪里？

报告摘要和完整报告保存在 SQLite 数据库中，默认路径为：

```text
data/app.db
```

模型配置保存在：

```text
backend/data/settings.json
```

## 后续可扩展方向

- 接入 OCR，支持扫描版 PDF 简历。
- 增加 Word / PDF 优化版简历导出。
- 增加账号体系和多用户报告管理。
- 使用 PostgreSQL 替换 SQLite。
- 接入向量库，沉淀岗位关键词库和优秀简历表达库。
- 增加 GitHub 项目链接分析，提高项目经历可信度。
