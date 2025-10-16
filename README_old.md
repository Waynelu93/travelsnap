# 补打卡 Web Application

一个智能旅游打卡照片生成应用，集成Google Maps和Gemini AI。

## 功能特性

- 🔐 Google OAuth 2.0 登录
- 📍 读取Google Maps保存的景点列表
- 📸 上传个人照片
- 🎨 使用Gemini 2.5 Flash Image (Nano Banana) AI生成旅游打卡照片
- 🖼️ 照片画廊管理

## 技术栈

### 后端
- Python 3.9+
- FastAPI
- SQLAlchemy
- Google Gemini API
- Google Maps API

### 前端
- React 18
- TypeScript
- Vite
- Tailwind CSS
- React Router

## 快速开始

### 前置要求

1. Python 3.9 或更高版本
2. Node.js 18 或更高版本
3. uv (Python包管理器) - 安装：`curl -LsSf https://astral.sh/uv/install.sh | sh`
4. Google Cloud 项目（启用以下API）：
   - Google OAuth 2.0
   - Google Maps Places API
   - Google AI Studio API

### 后端设置

```bash
cd backend

# 使用 uv sync 自动创建虚拟环境并安装依赖（更快！）
uv sync

# 配置环境变量
cp .env.example .env
# 编辑.env文件，填入你的API密钥

# 运行后端（uv run 自动处理虚拟环境）
uv run uvicorn app.main:app --reload
```

### 前端设置

```bash
cd frontend
npm install
npm run dev
```

## 环境变量配置

在 `backend/.env` 文件中配置以下变量：

```env
# Google AI Studio API
GOOGLE_AI_API_KEY=your_gemini_api_key

# Google OAuth 2.0
GOOGLE_CLIENT_ID=your_client_id
GOOGLE_CLIENT_SECRET=your_client_secret
GOOGLE_REDIRECT_URI=http://localhost:8000/api/auth/google/callback

# Google Maps API
GOOGLE_MAPS_API_KEY=your_maps_api_key

# JWT Secret
SECRET_KEY=your_secret_key_here

# Database
DATABASE_URL=sqlite:///./app.db
```

## API 文档

后端运行后访问：
- Swagger UI: http://localhost:8000/docs
- ReDoc: http://localhost:8000/redoc

## 项目结构

```
补打卡/
├── backend/              # FastAPI 后端
│   ├── app/
│   │   ├── main.py      # FastAPI应用入口
│   │   ├── config.py    # 配置管理
│   │   ├── models.py    # 数据库模型
│   │   ├── database.py  # 数据库连接
│   │   ├── routers/     # API路由
│   │   ├── services/    # 业务逻辑
│   │   └── utils/       # 工具函数
│   ├── requirements.txt
│   └── .env.example
├── frontend/            # React 前端
│   ├── src/
│   │   ├── components/  # React组件
│   │   ├── pages/       # 页面组件
│   │   ├── services/    # API调用
│   │   ├── hooks/       # 自定义hooks
│   │   └── App.tsx
│   ├── package.json
│   └── vite.config.ts
└── README.md
```

## License

MIT

