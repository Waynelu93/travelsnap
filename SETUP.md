# 补打卡 Web Application - 详细设置指南

## 前置条件

- Python 3.9+ 已安装
- Node.js 18+ 已安装
- uv (Python包管理器) 已安装 - 安装方式：`curl -LsSf https://astral.sh/uv/install.sh | sh`
- Google Cloud项目已创建

## 第一步：配置Google Cloud

### 1. 创建Google Cloud项目

#### 步骤1：访问Google Cloud Console

1. 打开浏览器，访问 [Google Cloud Console](https://console.cloud.google.com/)
2. 使用您的Google账号登录
3. 如果这是您第一次使用Google Cloud，可能需要同意服务条款

#### 步骤2：创建新项目

1. 在页面顶部的导航栏中，点击项目下拉菜单（显示为"选择项目"或当前项目名称）
2. 在弹出的对话框中，点击右上角的 **"新建项目"** 按钮
3. 填写项目信息：
   - **项目名称**：输入一个有意义的名称，例如 "补打卡应用" 或 "Travel Check-in App"
   - **项目ID**：系统会自动生成，您也可以自定义（注意：项目ID创建后不可更改）
   - **位置**：可以选择组织，或保持默认的"无组织"
4. 点击 **"创建"** 按钮
5. 等待项目创建完成（通常需要几秒钟）
6. 项目创建完成后，确保在顶部导航栏中选择了刚创建的项目

#### 步骤3：启用必需的API

**3.1 启用Google Maps Places API**

1. 在左侧导航菜单中，点击 **"API和服务"** > **"库"**（或直接访问 [API库](https://console.cloud.google.com/apis/library)）
2. 在搜索框中输入 **"Places API"** 或 **"Google Maps Places API"**
3. 在搜索结果中找到 **"Places API (New)"** 或 **"Places API"**，点击进入
4. 点击蓝色的 **"启用"** 按钮
5. 等待API启用完成（几秒钟）
6. 启用成功后，您会看到API的详情页面

**3.2 启用Google+ API（用于OAuth 2.0）**

1. 返回到API库页面（点击左侧 **"库"**）
2. 在搜索框中输入 **"Google+ API"**
3. 点击 **"Google+ API"** 进入
4. 点击 **"启用"** 按钮

**3.3 启用People API（用于获取用户信息）**

1. 返回到API库页面
2. 在搜索框中输入 **"People API"** 或 **"Google People API"**
3. 点击 **"Google People API"** 进入
4. 点击 **"启用"** 按钮

**验证API已启用**

- 点击左侧 **"API和服务"** > **"已启用的API和服务"**
- 确认以下API出现在列表中：
  - Places API
  - Google+ API  
  - People API

### 2. 创建OAuth 2.0凭据

#### 步骤1：配置OAuth同意屏幕

在创建OAuth凭据之前，您需要先配置OAuth同意屏幕：

1. 在左侧导航菜单中，点击 **"API和服务"** > **"OAuth同意屏幕"**
2. 选择用户类型：
   - **内部**：仅限您的组织成员使用（需要Google Workspace账号）
   - **外部**：任何Google账号都可以使用（推荐用于测试）
3. 点击 **"创建"** 按钮
4. 填写应用信息：
   - **应用名称**：输入 "补打卡应用" 或您喜欢的名称
   - **用户支持电子邮件**：选择您的邮箱
   - **应用首页**：可以暂时留空或填写 `http://localhost:5173`
   - **授权网域**：暂时留空（本地开发不需要）
   - **开发者联系信息**：填写您的邮箱地址
5. 点击 **"保存并继续"**
6. 在"范围"页面，点击 **"添加或移除范围"**：
   - 选择 `.../auth/userinfo.email`
   - 选择 `.../auth/userinfo.profile`
   - 选择 `openid`
7. 点击 **"更新"**，然后点击 **"保存并继续"**
8. 在"测试用户"页面（如果是外部应用）：
   - 点击 **"添加用户"**
   - 添加您的测试账号邮箱
   - 点击 **"保存并继续"**
9. 查看摘要，然后点击 **"返回到信息中心"**

#### 步骤2：创建OAuth 2.0客户端ID

1. 在左侧导航菜单中，点击 **"API和服务"** > **"凭据"**
2. 点击页面顶部的 **"+ 创建凭据"** 按钮
3. 在下拉菜单中选择 **"OAuth 2.0 客户端ID"**
4. 选择应用类型：选择 **"Web 应用"**
5. 填写详细信息：
   - **名称**：输入 "补打卡Web客户端" 或您喜欢的名称
   - **已获授权的JavaScript来源**：
     - 点击 **"+ 添加URI"**
     - 输入：`http://localhost:5173` （**注意：不要加斜杠！**）
     - 再次点击 **"+ 添加URI"**
     - 输入：`http://localhost:8000` （**注意：不要加斜杠！**）
   - **已获授权的重定向URI**：
     - 点击 **"+ 添加URI"**
     - 输入：`http://localhost:8000/api/auth/google/callback` （这里可以有路径）
6. 点击 **"创建"** 按钮
7. 在弹出的对话框中，您会看到：
   - **您的客户端ID**：复制并保存这个值
   - **您的客户端密钥**：复制并保存这个值
   - 点击 **"确定"**

**重要**：请妥善保管客户端ID和客户端密钥，稍后配置后端时会用到。

#### ⚠️ 常见错误解决

**错误信息**：`Invalid Origin: URIs must not contain a path or end with "/".`

**原因**：在"已获授权的JavaScript来源"字段中输入了错误的URI格式。

**正确格式**：
- ✅ 正确：`http://localhost:5173`
- ✅ 正确：`http://localhost:8000`
- ❌ 错误：`http://localhost:5173/`（不要以斜杠结尾）
- ❌ 错误：`http://localhost:5173/callback`（不要包含路径）

**注意区别**：
- **JavaScript来源**：只能是 `协议://域名:端口`，不能有路径或尾部斜杠
- **重定向URI**：可以包含完整路径，如 `http://localhost:8000/api/auth/google/callback`

### 3. 获取Google Maps API密钥

1. 在左侧导航菜单中，点击 **"API和服务"** > **"凭据"**（如果您还在凭据页面，可以跳过此步）
2. 点击页面顶部的 **"+ 创建凭据"** 按钮
3. 在下拉菜单中选择 **"API密钥"**
4. 系统会立即生成一个API密钥，并显示在弹出的对话框中
5. **重要**：复制并保存这个API密钥
6. （推荐）点击 **"限制密钥"** 来增加安全性：
   - **API限制**：选择 **"限制密钥"**
   - 在API列表中勾选：
     - **Places API**
     - **Maps JavaScript API**（如果将来需要在前端显示地图）
   - **应用限制**：对于本地开发，可以选择 **"无"**；对于生产环境，建议选择 **"HTTP引荐来源网址"** 或 **"IP地址"**
7. 点击 **"保存"** 按钮
8. 您的API密钥已创建完成

### 4. 获取Gemini API密钥

Gemini API密钥是通过Google AI Studio获取的，这是一个独立的服务（与Google Cloud分开）。

1. 打开浏览器，访问 [Google AI Studio](https://aistudio.google.com/)
2. 使用您的Google账号登录（建议使用与Google Cloud相同的账号）
3. 如果这是您第一次访问，可能需要：
   - 同意服务条款
   - 选择您的国家/地区
4. 在页面左侧导航栏，点击 **"Get API key"** 或 **"获取API密钥"**
5. 在API密钥页面，点击 **"Create API key"** 或 **"创建API密钥"** 按钮
6. 选择关联的Google Cloud项目：
   - **选项1**：选择 **"Create API key in new project"**（创建新项目）
   - **选项2**：选择您之前创建的Google Cloud项目（推荐）
7. 点击 **"Create API key"** 按钮
8. 系统会生成一个API密钥并显示在屏幕上
9. **重要**：点击复制按钮，保存这个API密钥（这个密钥不会再次完整显示）
10. 点击 **"Got it"** 或 **"知道了"** 关闭对话框

**注意事项**：
- Gemini API有免费配额限制，请查看 [定价信息](https://ai.google.dev/pricing)
- 免费层通常每分钟有请求次数限制
- 如果需要更高配额，可能需要升级到付费版本

**测试API密钥**：
您可以在Google AI Studio的 Playground 中测试您的API密钥是否正常工作。

## 第二步：后端设置

### 1. 同步依赖（使用 uv sync）

`uv sync` 会自动创建虚拟环境、安装依赖，并锁定版本，一步到位！

```bash
cd backend

# 使用 uv sync 自动处理一切（推荐！）
uv sync

# uv sync 会：
# 1. 自动创建 .venv 虚拟环境（如果不存在）
# 2. 读取 pyproject.toml 安装所有依赖
# 3. 生成 uv.lock 锁定文件（类似 package-lock.json）
# 4. 确保依赖版本一致性

# 注意：使用 uv run 命令时不需要手动激活虚拟环境
# 如果需要手动激活：
# macOS/Linux: source .venv/bin/activate
# Windows: .venv\Scripts\activate
```

### 2. 配置环境变量

复制示例配置文件：
```bash
cp .env.example .env
```

编辑 `.env` 文件，填入你的API密钥：

```env
# Google AI Studio API (Gemini)
GOOGLE_AI_API_KEY=your_gemini_api_key_here

# Google OAuth 2.0
GOOGLE_CLIENT_ID=your_google_client_id
GOOGLE_CLIENT_SECRET=your_google_client_secret
GOOGLE_REDIRECT_URI=http://localhost:8000/api/auth/google/callback

# Google Maps API
GOOGLE_MAPS_API_KEY=your_google_maps_api_key

# JWT Secret (generate a random string)
SECRET_KEY=your_random_secret_key_min_32_characters

# Database
DATABASE_URL=sqlite:///./app.db

# Application
FRONTEND_URL=http://localhost:5173
BACKEND_URL=http://localhost:8000

# Upload settings
UPLOAD_DIR=uploads
MAX_UPLOAD_SIZE=10485760
```

### 3. 运行后端

```bash
# 使用 uv run 运行（自动处理虚拟环境）
uv run uvicorn app.main:app --reload
```

后端将在 http://localhost:8000 运行

访问 http://localhost:8000/docs 查看API文档

## 第三步：前端设置

### 1. 安装依赖

打开新终端：

```bash
cd frontend
npm install
```

### 2. 配置环境变量（可选）

如果需要自定义API URL：

```bash
cp .env.example .env
```

编辑 `.env` 文件（默认配置通常已足够）：

```env
VITE_API_URL=http://localhost:8000
```

### 3. 运行前端

```bash
npm run dev
```

前端将在 http://localhost:5173 运行

## 第四步：测试应用

1. 在浏览器中打开 http://localhost:5173
2. 点击"使用 Google 登录"
3. 授权应用访问您的Google账号
4. 登录成功后，您将被重定向到Dashboard

## 使用流程

### 1. 添加景点

- 进入"景点"页面
- 搜索您想去的旅游景点（例如："埃菲尔铁塔"）
- 点击"保存景点"

### 2. 上传照片

- 进入"上传照片"页面
- 拖拽或点击上传您的个人照片
- 支持 JPG/PNG 格式，最大 10MB

### 3. 生成AI打卡照片

- 进入"生成"页面
- 选择一张您上传的照片
- 选择一个保存的景点
- 点击"生成打卡照片"
- 等待AI生成（可能需要几秒钟）

### 4. 查看画廊

- 进入"画廊"页面
- 查看所有生成的照片
- 点击照片可以查看详情、下载或删除

## 故障排除

### 后端问题

**问题：模块导入错误**
```bash
# 重新同步依赖（使用 uv sync）
uv sync

# 或者清理并重新创建环境
rm -rf .venv uv.lock
uv sync
```

**问题：数据库错误**
```bash
# 删除旧数据库并重新创建
rm app.db
# 重启后端服务器
```

**问题：Google API错误**
- 检查 `.env` 文件中的API密钥是否正确
- 确认Google Cloud项目中相应的API已启用
- 检查OAuth重定向URI是否正确配置

### 前端问题

**问题：依赖安装失败**
```bash
# 清除缓存并重新安装
rm -rf node_modules package-lock.json
npm install
```

**问题：CORS错误**
- 确保后端正在运行
- 检查 `vite.config.ts` 中的代理配置
- 确认 `.env` 文件中的 `FRONTEND_URL` 正确

**问题：登录后重定向失败**
- 检查浏览器控制台的错误信息
- 确认后端的 `FRONTEND_URL` 配置正确
- 清除浏览器缓存和localStorage

### Gemini API问题

**问题：图片生成失败**
- 确认Gemini API密钥有效
- 检查API配额是否用尽
- 查看后端日志获取详细错误信息
- 确保上传的图片格式正确（JPG/PNG）

## 生产部署注意事项

1. **安全性**
   - 更换 `SECRET_KEY` 为强随机字符串
   - 使用环境变量管理所有敏感信息
   - 配置HTTPS
   - 限制CORS允许的源

2. **数据库**
   - 迁移到PostgreSQL或MySQL
   - 定期备份数据库

3. **文件存储**
   - 考虑使用云存储（如Google Cloud Storage, AWS S3）
   - 实现CDN加速

4. **性能优化**
   - 使用Redis缓存用户会话
   - 实现API速率限制
   - 优化图片大小和格式

5. **监控**
   - 配置日志记录
   - 设置错误报告
   - 监控API使用量

## 技术支持

如有问题，请查看：
- 后端日志：控制台输出
- 前端日志：浏览器开发者工具控制台
- API文档：http://localhost:8000/docs

参考资料：
- [Gemini API文档](https://ai.google.dev/gemini-api/docs)
- [Google Maps API文档](https://developers.google.com/maps/documentation)
- [FastAPI文档](https://fastapi.tiangolo.com/)
- [React文档](https://react.dev/)

