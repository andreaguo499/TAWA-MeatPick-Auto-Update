# 启动真实API完整指南

## 🎯 目标
确保前端使用真实数据库API，而不是Mock数据。

## 📋 前置条件
1. ✅ Python虚拟环境: `D:\File\AI\TAWAenv`
2. ✅ MongoDB数据库运行中
3. ✅ 项目代码: `D:\File\AI\TAWA-main`

## 🚀 快速启动（推荐）

### 方法1: 使用批处理脚本（最简单）
```batch
# 双击运行
start_real_api.bat
```

### 方法2: 手动启动
```powershell
# 1. 激活虚拟环境
C:\Windows\System32\WindowsPowerShell\v1.0\powershell.exe -NoExit -ExecutionPolicy Bypass -Command "cd 'D:\File\AI'; .\TAWAenv\Scripts\activate"

# 2. 设置API模式
$env:API_MODE="database"

# 3. 启动API
cd 'D:\File\AI\TAWA-main'
python run_api.py
```

## ✅ 验证API模式

### 1. 检查API状态
访问: http://localhost:8000/
期望响应:
```json
{
  "message": "Task Review API is running",
  "mode": "database"
}
```

### 2. 使用验证脚本
```batch
python verify_api_mode.py
```

### 3. 检查前端Network面板
1. 打开浏览器开发者工具
2. 访问前端应用: http://localhost:3000
3. 查看Network面板
4. 确认请求发送到: `http://localhost:8000/api/tasks/human-review`

## 🔧 故障排除

### 问题1: API模式仍然是"mock"
**解决方案:**
```powershell
# 确认环境变量设置
echo $env:API_MODE
# 应该显示: database

# 如果没有设置，重新设置
$env:API_MODE="database"

# 重启API服务
```

### 问题2: 数据库连接失败
**检查MongoDB:**
```bash
# 检查MongoDB是否运行
netstat -an | findstr 27017

# 启动MongoDB (如果需要)
mongod --dbpath "C:\data\db"
```

### 问题3: 前端无法连接后端
**检查CORS配置:**
- 后端已配置CORS允许 `http://localhost:3000`
- 前端API基础URL: `http://localhost:8000/api`

### 问题4: 端口冲突
**检查端口占用:**
```bash
# 检查8000端口
netstat -an | findstr 8000

# 检查3000端口
netstat -an | findstr 3000
```

## 📊 预期行为对比

### Mock模式 (错误)
- API响应: `{"mode": "mock"}`
- 数据来源: 硬编码的模拟数据
- 数据特点: 固定不变的测试数据

### Database模式 (正确)
- API响应: `{"mode": "database"}`
- 数据来源: MongoDB数据库
- 数据特点: 真实的业务数据

## 🎯 验证清单

- [ ] 虚拟环境已激活
- [ ] 环境变量 `API_MODE=database` 已设置
- [ ] 后端API服务启动成功
- [ ] API状态显示 `"mode": "database"`
- [ ] MongoDB连接正常
- [ ] 前端能正常加载任务列表
- [ ] Network面板显示请求到正确API端点
- [ ] 任务数据来自数据库而非Mock

## 📝 日志检查

### 后端启动日志
```
INFO:     Uvicorn running on http://0.0.0.0:8000 (Press CTRL+C to quit)
INFO:     Started reloader process
INFO:     Started server process
INFO:     Waiting for application startup.
INFO:     Application startup complete.
```

### 数据库连接日志
```
INFO: Successfully connected to MongoDB: tawa_workflow_system
```

## 🚨 紧急回退
如果真实API有问题，可以临时切换回Mock模式：
```powershell
$env:API_MODE="mock"
# 重启API服务
```

但请记住，Mock模式只用于开发测试，生产环境必须使用Database模式。
