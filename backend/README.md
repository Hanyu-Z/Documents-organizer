# 智能文档聚类系统 - 后端

基于大模型意图驱动的办公文件动态语义聚类与交互系统的后端服务。

## 技术栈

- **框架**: FastAPI
- **Python版本**: 3.10+
- **LLM**: 豆包API (Volcengine ARK)
- **向量模型**: doubao-embedding-large-text-250515
- **聚类算法**: scikit-learn (K-Means)

## 功能特性

### 1. 文件系统扫描
- 支持本地文件系统扫描
- 自动排除系统目录
- 支持项目文件夹识别
- 支持多种文件格式

### 2. 文件内容提取
- 提取文件名、标题、描述
- 支持PDF、Word、Markdown、代码文件
- 提取文件元数据（创建日期、大小等）

### 3. 语义向量化
- 使用豆包Embedding模型
- 批量处理支持
- 高效向量存储

### 4. 智能聚类
- 语义相似度聚类
- 时间因素考虑
- 项目包结构保持
- AI内部分类（资料/参考/执行/测试）

## 安装部署

### 1. 环境准备

```bash
# 创建虚拟环境
python3 -m venv venv
source venv/bin/activate  # Linux/Mac
# 或
venv\Scripts\activate  # Windows

# 安装依赖
pip install -r requirements.txt
```

### 2. 配置环境变量

```bash
# 复制环境变量模板
cp .env.example .env

# 编辑.env文件，填入你的豆包API Key
ARK_API_KEY=your_api_key_here
```

### 3. 启动服务

```bash
# 开发模式
python -m uvicorn app.main:app --reload --host 0.0.0.0 --port 8000

# 生产模式
python -m uvicorn app.main:app --host 0.0.0.0 --port 8000 --workers 4
```

服务启动后访问: http://localhost:8000

API文档: http://localhost:8000/docs

## API接口

### 1. 启动文件扫描
```http
POST /api/scan/start
Content-Type: application/json

{
  "path": "/Users/username/Desktop",
  "recursive": true,
  "max_depth": 5,
  "exclude_patterns": ["*.tmp", "*.log"]
}
```

### 2. 获取扫描进度
```http
GET /api/scan/progress
```

### 3. 创建聚类
```http
POST /api/cluster
Content-Type: application/json

{
  "intent": "整理我的学习资料",
  "num_clusters": 5,
  "include_time": true,
  "include_projects": true
}
```

### 4. 获取文件列表
```http
GET /api/files
```

### 5. 重命名聚类
```http
POST /api/cluster/{cluster_id}/rename
Content-Type: application/json

{
  "new_name": "新的聚类名称"
}
```

### 6. 导出聚类
```http
POST /api/cluster/{cluster_id}/export
```

## 项目结构

```
backend/
├── app/
│   ├── api/              # API路由
│   ├── core/             # 核心配置
│   │   └── config.py     # 系统配置
│   ├── models/           # 数据模型
│   │   └── schemas.py    # Pydantic模型定义
│   ├── services/         # 业务逻辑
│   │   ├── file_scanner.py    # 文件扫描
│   │   ├── embedding.py       # 内容提取和向量化
│   │   └── cluster.py         # 聚类算法
│   └── main.py           # FastAPI应用
├── tests/                # 测试文件
├── requirements.txt      # 依赖列表
├── .env.example          # 环境变量模板
└── README.md             # 本文件
```

## 测试API连接

运行测试脚本验证豆包API连接:

```bash
python test_doubao_api.py
```

## 注意事项

1. **API密钥安全**: 请勿将`.env`文件提交到版本控制系统
2. **文件权限**: 确保程序有权限访问目标目录
3. **系统目录**: 默认会排除系统目录，避免误删重要文件
4. **性能考虑**: 大量文件处理时建议分批进行

## 开发团队

清华大学全球创新学院（GIX）- 大模型与生成式人工智能课程项目

- 周天騄 [2025214867]
- 张韩煜 [2025214873]
- 胡永浩 [2025280628]
- 丘阅微 [2025280627]

## 许可证

本项目仅用于课程学习和研究目的。
