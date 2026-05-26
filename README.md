# 智能文档聚类系统

基于大模型意图驱动的办公文件动态语义聚类与交互系统

清华大学全球创新学院（GIX）- 大模型与生成式人工智能课程项目

## 项目概述

本系统是一个基于大语言模型的智能文档管理助手，能够通过理解用户的自然语言意图，对本地文件系统进行语义聚类，帮助用户高效组织和管理文档。

### 核心特性

- **🤖 AI驱动**: 使用豆包大模型进行语义理解和智能分类
- **📁 本地扫描**: 支持扫描本地文件系统，自动排除系统目录
- **🎯 意图识别**: 支持自然语言描述整理意图，智能匹配文件
- **📊 多维聚类**: 结合语义相似度、时间因素和项目结构进行聚类
- **🗂️ 智能分类**: 自动将文件分为资料、参考、执行、测试四类
- **💬 友好交互**: 直观的Web界面，支持重命名、导出等操作

## 技术架构

### 后端技术栈
- **框架**: FastAPI (Python 3.10+)
- **LLM**: 豆包API (Volcengine ARK)
- **向量模型**: doubao-embedding-large-text-250515
- **聚类算法**: scikit-learn (K-Means)
- **文档解析**: pypdf, python-docx, markdown

### 前端技术栈
- **框架**: React 18 + TypeScript
- **构建工具**: Vite
- **UI库**: Tailwind CSS
- **图标**: Lucide React
- **HTTP客户端**: Axios

## 快速开始

### 环境要求

- Python 3.10+
- Node.js 16+
- 豆包API Key

### 1. 克隆项目

```bash
git clone <repository-url>
cd Documents-organizer
```

### 2. 后端设置

```bash
cd backend

# 创建虚拟环境
python3 -m venv venv
source venv/bin/activate  # Linux/Mac
# venv\Scripts\activate  # Windows

# 安装依赖
pip install -r requirements.txt

# 配置环境变量
cp .env.example .env
# 编辑 .env 文件，填入你的豆包API Key
```

### 3. 前端设置

```bash
cd frontend

# 安装依赖
npm install

# 配置环境变量（可选）
cp .env.example .env
```

### 4. 启动服务

**方法1：快速启动（推荐）**
```bash
./quick-start.sh
```

**方法2：交互式启动**
```bash
./start.sh
# 选择选项 3 同时启动前后端服务
```

**方法3：手动启动**

**终端1 - 启动后端:**
```bash
cd backend
./start_simple.sh
```

**终端2 - 启动前端:**
```bash
cd frontend
npm run dev
```

### 5. 访问应用

- 前端界面: http://localhost:5173
- 后端API: http://localhost:8000
- API文档: http://localhost:8000/docs

## 使用流程

1. **选择文件夹**: 选择要整理的文件夹（桌面、文档、下载等）
2. **扫描文件**: 系统自动扫描并分析文件内容
3. **设置意图**: （可选）描述你的整理意图
4. **配置参数**: 设置聚类数量、是否考虑时间等
5. **查看结果**: 浏览智能聚类结果
6. **交互操作**: 重命名聚类、导出文件等

## 项目结构

```
Documents-organizer/
├── backend/               # 后端服务
│   ├── app/
│   │   ├── api/          # API路由
│   │   ├── core/         # 核心配置
│   │   ├── models/       # 数据模型
│   │   ├── services/     # 业务逻辑
│   │   └── main.py       # FastAPI应用
│   ├── requirements.txt
│   └── README.md
├── frontend/             # 前端应用
│   ├── src/
│   │   ├── components/   # React组件
│   │   ├── services/     # API服务
│   │   ├── types/        # TypeScript类型
│   │   └── App.tsx       # 主应用
│   ├── package.json
│   └── README.md
├── docs/                 # 项目文档
├── prd.md               # 产品需求文档
└── README.md            # 本文件
```

## 功能演示

### 文件扫描
- 支持多种文件格式（PDF、Word、Markdown、代码文件等）
- 自动提取文件标题、描述和元数据
- 实时显示扫描进度

### 智能聚类
- 基于语义相似度的文档聚类
- 考虑文件创建时间因素
- 保持项目文件夹结构

### 内部分类
- **参考文件**: README、配置文件等
- **资料文件**: 文档、论文等
- **执行文件**: 代码、脚本等
- **测试文件**: 测试用例等

## API文档

启动后端服务后，访问 http://localhost:8000/docs 查看完整的API文档。

### 主要接口

- `POST /api/scan/start` - 启动文件扫描
- `GET /api/scan/progress` - 获取扫描进度
- `POST /api/cluster` - 创建聚类
- `GET /api/files` - 获取文件列表
- `POST /api/cluster/{id}/rename` - 重命名聚类
- `POST /api/cluster/{id}/export` - 导出聚类

## 配置说明

### 后端配置 (.env)

```bash
# 豆包API配置
ARK_API_KEY=your_api_key_here
ARK_BASE_URL=https://ark.cn-beijing.volces.com/api/v3

# Embedding模型
EMBEDDING_MODEL=doubao-embedding-large-text-250515

# 系统配置
MAX_FILE_SIZE=52428800      # 最大文件大小 50MB
BATCH_SIZE=10               # 批量处理数量
MAX_FILES=1000             # 最大文件数

# 聚类配置
DEFAULT_CLUSTERS=5          # 默认聚类数量
TIME_WEIGHT=0.2            # 时间权重
SEMANTIC_WEIGHT=0.8        # 语义权重
```

### 前端配置 (.env)

```bash
VITE_API_URL=http://localhost:8000
```

## 测试API连接

运行测试脚本验证豆包API连接：

```bash
cd backend
python test_doubao_api.py
```

## 开发团队

- 周天騄 [2025214867]
- 张韩煜 [2025214873]
- 胡永浩 [2025280628]
- 丘阅微 [2025280627]

清华大学全球创新学院（GIX）

## 课程信息

- **课程名称**: 大模型与生成式人工智能
- **课程编号**: 80240802-0
- **作业类型**: 编程作业（占总成绩 45%）
- **提交日期**: 2026年5月

## 许可证

本项目仅用于课程学习和研究目的。

## 致谢

感谢豆包（Volcengine ARK）提供的大语言模型API支持。
