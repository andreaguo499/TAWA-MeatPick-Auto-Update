# TAWA 部署清单

## 📝 快速检查清单

在部署到新电脑之前，使用此清单确保所有准备工作已完成。

---

## ✅ 第一阶段：软件安装（约 30-60 分钟）

### 必需软件
- [ ] **Python 3.8+** 已安装
  - 验证: `python --version`
  - 下载: https://www.python.org/downloads/
  - ⚠️ 安装时勾选 "Add Python to PATH"

- [ ] **Node.js 16+** 已安装
  - 验证: `node --version` 和 `npm --version`
  - 下载: https://nodejs.org/ (LTS 版本)

- [ ] **MongoDB** 已安装或配置
  - 选项 A (本地): 验证 `mongosh` 或 `mongo`
  - 选项 B (云端): MongoDB Atlas 连接字符串已获取
  - 下载: https://www.mongodb.com/try/download/community

- [ ] **Tesseract OCR** 已安装
  - 验证: `tesseract --version`
  - 下载: https://github.com/UB-Mannheim/tesseract/wiki
  - ⚠️ 必须添加到系统 PATH

- [ ] **Google Gemini API Key** 已获取
  - 获取: https://makersuite.google.com/app/apikey

---

## ✅ 第二阶段：项目文件（约 5 分钟）

### 复制项目
- [ ] `TAWA-main` 文件夹已复制到目标位置
- [ ] 项目路径已记录: `_____________________`

### 核心文件检查
- [ ] `form_recognizer.py` 存在
- [ ] `run_api.py` 存在
- [ ] `requirements.txt` 存在
- [ ] `api/` 目录存在
- [ ] `config/` 目录存在
- [ ] `models/` 目录存在
- [ ] `frontend/` 目录存在

---

## ✅ 第三阶段：依赖安装（约 10-15 分钟）

### Python 依赖
- [ ] 已运行: `pip install -r requirements.txt`
- [ ] 关键包已安装:
  - [ ] `fastapi`
  - [ ] `pymongo`
  - [ ] `google-generativeai`
  - [ ] `pytesseract`
  - [ ] `pdf2image`

### 前端依赖
- [ ] 已运行: `cd frontend && npm install`
- [ ] `node_modules` 目录已创建

---

## ✅ 第四阶段：配置文件（约 5 分钟）

### .env 文件
- [ ] `.env` 文件已在项目根目录创建
- [ ] `GOOGLE_API_KEY` 已设置
- [ ] `MONGO_URL` 已设置
- [ ] `DATABASE_NAME` 已设置
- [ ] `API_MODE` 已设置 (通常为 `database`)

### 示例 .env 内容：
```env
GOOGLE_API_KEY=你的API密钥
MONGO_URL=mongodb://localhost:27017/
DATABASE_NAME=tawa_workflow_system
API_MODE=database
```

### 必需文件夹
- [ ] `input_pdfs/` 存在
- [ ] `input_pdfs/processed/` 存在
- [ ] `gemini_output/` 存在

---

## ✅ 第五阶段：启动测试（约 5-10 分钟）

### 后端启动
- [ ] 命令执行: `python run_api.py`
- [ ] 显示: "Application startup complete"
- [ ] 浏览器访问 http://localhost:8000 正常
- [ ] API 文档访问 http://localhost:8000/docs 正常

### 前端启动
- [ ] 命令执行: `cd frontend && npm start`
- [ ] 浏览器自动打开 http://localhost:3000
- [ ] 任务列表页面正常显示
- [ ] 无控制台错误（F12 查看）

### PDF 识别引擎启动
- [ ] 命令执行: `python form_recognizer.py`
- [ ] 显示: "等待新的PDF文件..."
- [ ] 监控 `input_pdfs` 文件夹

---

## ✅ 第六阶段：功能验证（约 5 分钟）

### 系统连通性测试
- [ ] 后端健康检查通过
  - 访问: http://localhost:8000
  - 响应: `{"status":"healthy","api_mode":"database"}`

- [ ] MongoDB 连接成功
  - 运行: `python check_api_mode.py`
  - 显示: "MongoDB连接成功"

- [ ] PDF 识别测试
  - 放入测试 PDF 到 `input_pdfs/`
  - PDF 移动到 `input_pdfs/processed/`
  - 生成输出到 `gemini_output/`

- [ ] 前端-后端通信正常
  - 前端可以获取任务列表
  - 任务详情可以正常打开

---

## 🔧 可选：批处理脚本配置

如果使用批处理脚本启动：

### start_real_api.bat
- [ ] 已修改虚拟环境路径（第 9 行）
- [ ] 已修改项目路径（第 26 行）

### start_frontend.bat
- [ ] 已修改前端路径（第 20 行）

---

## 🛠️ 快速环境检查

### 自动检查脚本
- [ ] 运行: `python check_deployment.py`
  - 自动检查所有环境和依赖
  - 生成详细报告

- [ ] 运行: `check_deployment.bat`
  - Windows 批处理版本快速检查

---

## 📋 端口占用检查

- [ ] 端口 8000 可用（后端 API）
- [ ] 端口 3000 可用（前端）
- [ ] 端口 27017 可用（MongoDB，如果本地安装）

**检查端口命令**:
```bash
netstat -ano | findstr :8000
netstat -ano | findstr :3000
```

---

## 🚨 常见问题预检

### Python 环境
- [ ] Python 在系统 PATH 中
- [ ] pip 可以正常使用
- [ ] 虚拟环境已激活（如果使用）

### Node.js 环境
- [ ] Node.js 在系统 PATH 中
- [ ] npm 可以正常使用
- [ ] npm 使用正确的镜像源（国内用户）

### MongoDB
- [ ] MongoDB 服务正在运行
- [ ] 可以连接数据库
- [ ] 数据库名称正确

### Tesseract OCR
- [ ] Tesseract 在系统 PATH 中
- [ ] 可以识别图像文字

---

## 📊 部署完成验证

### 最终确认
- [ ] 三个组件同时运行无错误
  - 后端 API (端口 8000)
  - 前端界面 (端口 3000)
  - PDF 识别引擎

- [ ] 可以完成完整工作流
  1. 上传 PDF 文件
  2. 自动识别处理
  3. 前端查看任务
  4. 审核并提交
  5. 导出 Excel

---

## 📞 需要帮助？

### 问题排查
- [ ] 查看控制台日志输出
- [ ] 检查浏览器控制台（F12）
- [ ] 运行 `check_deployment.py` 诊断

### 文档参考
- [ ] `DEPLOYMENT_GUIDE.md` - 详细部署指南
- [ ] `快速部署步骤.md` - 快速参考
- [ ] `README.md` - 项目使用说明

---

## 📝 部署记录

**部署日期**: _______________  
**部署人员**: _______________  
**目标电脑**: _______________  
**Python 版本**: _______________  
**Node.js 版本**: _______________  
**MongoDB 类型**: [ ] 本地 [ ] Atlas  
**特殊配置**: _______________  

**遇到的问题**:
1. _______________
2. _______________

**解决方案**:
1. _______________
2. _______________

---

## ✨ 部署完成！

恭喜！如果所有检查项都已完成，系统已准备就绪。

**下一步**:
1. 培训用户使用系统
2. 准备测试 PDF 文件
3. 设置自动启动脚本（可选）
4. 配置数据备份策略（可选）

---

**版本**: 1.0  
**更新日期**: 2025-01-14  



