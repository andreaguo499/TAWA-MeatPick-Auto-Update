# TAWA 系统部署指南

## 📋 目录
1. [系统要求](#系统要求)
2. [部署前准备](#部署前准备)
3. [安装步骤](#安装步骤)
4. [配置说明](#配置说明)
5. [启动系统](#启动系统)
6. [验证部署](#验证部署)
7. [常见问题](#常见问题)

---

## 🖥️ 系统要求

### 必需软件
- **Python 3.8+** (推荐 3.9 或 3.10)
- **Node.js 16+** (推荐 18 LTS 或更高版本)
- **MongoDB** (本地或云端)
- **Tesseract OCR** (用于图像文字识别)
- **Google Cloud API Key** (用于 Gemini Vision API)

### 硬件要求
- 内存: 至少 8GB RAM
- 硬盘: 至少 10GB 可用空间
- 网络: 稳定的互联网连接（用于 Gemini API 调用）

---

## 📦 部署前准备

### 1. 安装 Python
- 下载地址: https://www.python.org/downloads/
- **重要**: 安装时勾选 "Add Python to PATH"
- 验证安装: 打开命令提示符，运行 `python --version`

### 2. 安装 Node.js
- 下载地址: https://nodejs.org/
- 推荐下载 LTS 版本
- 验证安装: 打开命令提示符，运行 `node --version` 和 `npm --version`

### 3. 安装 MongoDB

#### 选项 A: 本地安装 (推荐用于开发/测试)
- 下载地址: https://www.mongodb.com/try/download/community
- Windows 安装步骤:
  1. 下载 MongoDB Community Server
  2. 运行安装程序，选择 "Complete" 安装
  3. 勾选 "Install MongoDB as a Service"
  4. 安装完成后，MongoDB 服务会自动启动
- 验证安装: 打开命令提示符，运行 `mongosh`

#### 选项 B: 使用 MongoDB Atlas (云端，推荐用于生产环境)
- 注册地址: https://www.mongodb.com/cloud/atlas/register
- 创建免费集群（Free Tier）
- 获取连接字符串（稍后用于配置）

### 4. 安装 Tesseract OCR
- Windows 下载: https://github.com/UB-Mannheim/tesseract/wiki
- 下载并安装最新版本
- **重要**: 记住安装路径（默认: `C:\Program Files\Tesseract-OCR`）
- 将 Tesseract 添加到系统 PATH:
  1. 右键"此电脑" → 属性 → 高级系统设置
  2. 环境变量 → 系统变量 → Path → 编辑
  3. 添加 Tesseract 安装路径
- 验证安装: 打开新的命令提示符，运行 `tesseract --version`

### 5. 获取 Google Gemini API Key
1. 访问: https://makersuite.google.com/app/apikey
2. 使用 Google 账号登录
3. 点击 "Create API Key"
4. 复制 API Key（稍后用于配置）

---

## 🚀 安装步骤

### 步骤 1: 复制项目文件

将整个 `TAWA-main` 文件夹复制到目标电脑的任意位置，例如:
```
D:\Projects\TAWA-main
```
或
```
C:\Users\[用户名]\Documents\TAWA-main
```

### 步骤 2: 安装 Python 依赖

打开命令提示符（或 PowerShell），执行以下命令:

```bash
# 切换到项目目录（根据实际路径修改）
cd D:\Projects\TAWA-main

# 安装 Python 依赖包
pip install -r requirements.txt
```

**注意**: 如果安装过程中遇到错误，可以尝试:
```bash
# 使用国内镜像源加速（推荐）
pip install -r requirements.txt -i https://pypi.tuna.tsinghua.edu.cn/simple

# 或使用阿里云镜像
pip install -r requirements.txt -i https://mirrors.aliyun.com/pypi/simple/
```

### 步骤 3: 安装前端依赖

```bash
# 进入前端目录
cd frontend

# 安装 Node.js 依赖
npm install

# 如果速度慢，可以使用淘宝镜像
npm install --registry=https://registry.npmmirror.com

# 返回项目根目录
cd ..
```

### 步骤 4: 创建必需文件夹

```bash
# 在项目根目录下创建必需的文件夹
mkdir input_pdfs\processed
mkdir gemini_output
```

或者手动创建以下文件夹结构:
```
TAWA-main/
├── input_pdfs/
│   └── processed/
└── gemini_output/
```

---

## ⚙️ 配置说明

### 步骤 5: 配置环境变量

在项目根目录（`TAWA-main/`）创建 `.env` 文件:

```env
# Google Gemini API 配置
GOOGLE_API_KEY=你的_Google_API_密钥

# MongoDB 数据库配置
# 本地 MongoDB
MONGO_URL=mongodb://localhost:27017/

# 如果使用 MongoDB Atlas（云端），格式如下:
# MONGO_URL=mongodb+srv://用户名:密码@集群地址/数据库名?retryWrites=true&w=majority

# 数据库名称
DATABASE_NAME=tawa_workflow_system

# API 模式（database 为真实数据库模式，mock 为测试模式）
API_MODE=database
```

**重要配置项说明**:

1. **GOOGLE_API_KEY**: 必须填写有效的 Gemini API 密钥
2. **MONGO_URL**: 
   - 本地 MongoDB: `mongodb://localhost:27017/`
   - 云端 MongoDB Atlas: 从 Atlas 控制台获取连接字符串
3. **DATABASE_NAME**: 数据库名称，默认 `tawa_workflow_system`
4. **API_MODE**: 
   - `database`: 使用真实数据库（生产环境）
   - `mock`: 使用模拟数据（测试环境，无需 MongoDB）

---

## 🎬 启动系统

TAWA 系统由 **3 个独立组件** 组成，需要分别启动:

### 方式 A: 使用批处理脚本启动（推荐 Windows 用户）

#### 1. 启动后端 API

打开第一个命令提示符窗口:
```bash
# 进入项目目录
cd D:\Projects\TAWA-main

# 运行启动脚本
start_real_api.bat
```

**注意**: 需要先修改 `start_real_api.bat` 中的路径:
- 打开 `start_real_api.bat` 文件
- 修改第 9 行和第 26 行的路径为你的实际项目路径

#### 2. 启动前端界面

打开第二个命令提示符窗口:
```bash
# 进入项目目录
cd D:\Projects\TAWA-main

# 运行启动脚本
start_frontend.bat
```

**注意**: 需要先修改 `start_frontend.bat` 中的路径:
- 打开 `start_frontend.bat` 文件
- 修改第 20 行的路径为你的实际项目路径

#### 3. 启动 PDF 识别引擎

打开第三个命令提示符窗口:
```bash
# 进入项目目录
cd D:\Projects\TAWA-main

# 激活虚拟环境（如果使用）
# call .venv\Scripts\activate

# 运行 PDF 识别程序
python form_recognizer.py
```

---

### 方式 B: 手动启动（适用于所有系统）

#### 1. 启动后端 API

```bash
# 打开命令提示符，进入项目目录
cd D:\Projects\TAWA-main

# 设置环境变量
set API_MODE=database

# 启动后端
python run_api.py
```

**后端启动成功标志**:
- 显示: `Application startup complete.`
- 可访问: http://localhost:8000
- API 文档: http://localhost:8000/docs

#### 2. 启动前端

```bash
# 打开新的命令提示符，进入前端目录
cd D:\Projects\TAWA-main\frontend

# 启动前端开发服务器
npm start
```

**前端启动成功标志**:
- 浏览器自动打开 http://localhost:3000
- 显示 TAWA 登录或任务列表页面

#### 3. 启动 PDF 识别引擎

```bash
# 打开新的命令提示符，进入项目目录
cd D:\Projects\TAWA-main

# 运行 PDF 识别程序
python form_recognizer.py
```

**识别引擎启动成功标志**:
- 显示: `正在监控文件夹: D:\Projects\TAWA-main\input_pdfs`
- 显示: `等待新的PDF文件...`

---

## ✅ 验证部署

### 1. 验证后端 API

打开浏览器，访问以下地址:
- 健康检查: http://localhost:8000/
  - 应显示: `{"status":"healthy","api_mode":"database"}`
- API 文档: http://localhost:8000/docs
  - 应显示 Swagger UI 界面

### 2. 验证前端

- 访问: http://localhost:3000
- 应显示 TAWA 任务列表页面
- 界面应正常加载，无报错

### 3. 验证 PDF 识别功能

1. 复制一个测试 PDF 文件到 `input_pdfs/` 文件夹
2. 观察 `form_recognizer.py` 窗口的输出
3. 识别完成后，检查:
   - PDF 文件移动到 `input_pdfs/processed/`
   - 生成文件夹 `gemini_output/[PDF文件名]/`
   - 包含裁剪的图片和 JSON 结果文件

### 4. 验证数据库连接

```bash
# 打开命令提示符
python check_api_mode.py
```

应显示:
```
✓ MongoDB连接成功
✓ 数据库可用
```

---

## 🛠️ 常见问题

### 问题 1: MongoDB 连接失败
**错误**: `ServerSelectionTimeoutError: localhost:27017`

**解决方案**:
1. 确认 MongoDB 服务正在运行:
   ```bash
   # Windows: 检查服务
   services.msc  # 查找 MongoDB Server
   
   # 或使用命令
   sc query MongoDB
   ```
2. 如果服务未启动，启动 MongoDB:
   ```bash
   net start MongoDB
   ```
3. 检查 `.env` 中的 `MONGO_URL` 配置是否正确

### 问题 2: Tesseract 未找到
**错误**: `TesseractNotFoundError`

**解决方案**:
1. 确认 Tesseract 已安装
2. 将 Tesseract 添加到系统 PATH
3. 或在 `form_recognizer.py` 中指定路径:
   ```python
   pytesseract.pytesseract.tesseract_cmd = r'C:\Program Files\Tesseract-OCR\tesseract.exe'
   ```

### 问题 3: Gemini API 配额超限
**错误**: `ResourceExhausted: 429 Quota exceeded`

**解决方案**:
1. 检查 API 配额: https://makersuite.google.com/
2. 等待配额重置（通常每天重置）
3. 临时使用 mock 模式测试:
   ```bash
   python form_recognizer.py --use-mock-llm
   ```

### 问题 4: 前端无法连接后端
**错误**: 前端页面显示 "Network Error"

**解决方案**:
1. 确认后端 API 正在运行（http://localhost:8000）
2. 检查前端 API 配置:
   - 文件: `frontend/src/services/api.ts`
   - 确认 `baseURL` 为 `http://localhost:8000`
3. 检查浏览器控制台（F12）的错误信息

### 问题 5: Python 依赖安装失败
**错误**: 安装某些包时出现编译错误

**解决方案**:
1. 更新 pip:
   ```bash
   python -m pip install --upgrade pip
   ```
2. 使用预编译的二进制包:
   ```bash
   pip install --only-binary :all: -r requirements.txt
   ```
3. 如果仍失败，逐个安装依赖，跳过问题包后再处理

### 问题 6: 端口被占用
**错误**: `Error: Port 8000 is already in use`

**解决方案**:
1. 找到占用端口的进程:
   ```bash
   # Windows
   netstat -ano | findstr :8000
   
   # 查看进程
   tasklist | findstr [PID]
   ```
2. 终止占用端口的进程:
   ```bash
   taskkill /PID [PID] /F
   ```
3. 或修改配置使用其他端口

---

## 📝 启动检查清单

部署完成后，确认以下事项:

- [ ] Python 3.8+ 已安装并在 PATH 中
- [ ] Node.js 16+ 已安装并在 PATH 中
- [ ] MongoDB 已安装并运行（或配置了 Atlas 连接）
- [ ] Tesseract OCR 已安装并在 PATH 中
- [ ] `.env` 文件已创建并配置正确
- [ ] Python 依赖已安装 (`pip install -r requirements.txt`)
- [ ] 前端依赖已安装 (`npm install`)
- [ ] 必需文件夹已创建 (`input_pdfs/`, `gemini_output/`)
- [ ] 后端 API 正常启动（http://localhost:8000 可访问）
- [ ] 前端界面正常启动（http://localhost:3000 可访问）
- [ ] PDF 识别引擎正常运行（监控 `input_pdfs/` 文件夹）

---

## 🎯 快速启动命令总结

```bash
# 窗口 1: 后端 API
cd D:\Projects\TAWA-main
python run_api.py

# 窗口 2: 前端
cd D:\Projects\TAWA-main\frontend
npm start

# 窗口 3: PDF 识别引擎
cd D:\Projects\TAWA-main
python form_recognizer.py
```

---

## 📞 技术支持

如遇到其他问题:
1. 检查控制台日志输出
2. 查看 README.md 文档
3. 检查各组件的日志文件
4. 使用 `--help` 参数查看命令行选项

---

## 🔄 系统更新

当需要更新系统时:

```bash
# 更新 Python 依赖
pip install -r requirements.txt --upgrade

# 更新前端依赖
cd frontend
npm update
cd ..
```

---

**部署完成！祝使用愉快！** 🎉



