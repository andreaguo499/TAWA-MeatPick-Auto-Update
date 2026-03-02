# API模式配置指南

## 当前状态
后端API默认使用**Mock模式**，需要切换到**Database模式**来使用真实数据。

## 切换到真实API的步骤

### 1. 设置环境变量
在启动后端API之前，需要设置环境变量：

#### Windows PowerShell (推荐)
```powershell
# 激活虚拟环境
C:\Windows\System32\WindowsPowerShell\v1.0\powershell.exe -NoExit -ExecutionPolicy Bypass -Command "cd 'D:\File\AI'; .\TAWAenv\Scripts\activate"

# 设置API模式为database
$env:API_MODE="database"

# 启动后端API
cd 'D:\File\AI\TAWA-main'
python run_api.py
```

#### Windows CMD
```cmd
# 激活虚拟环境
cd D:\File\AI
TAWAenv\Scripts\activate

# 设置API模式
set API_MODE=database

# 启动后端API
cd D:\File\AI\TAWA-main
python run_api.py
```

### 2. 验证API模式
启动后端后，访问 `http://localhost:8000/` 查看API状态：
```json
{
  "message": "Task Review API is running",
  "mode": "database"
}
```

如果显示 `"mode": "database"`，说明已成功切换到真实API。

### 3. 前端配置确认
前端默认连接到 `http://localhost:8000/api`，无需额外配置。

### 4. 验证真实API
在浏览器开发者工具的Network面板中：
- 访问任务列表页面
- 查看Network请求
- 确认请求发送到 `http://localhost:8000/api/tasks/human-review`
- 检查响应数据是否来自数据库而不是Mock数据

## 常见问题

### Q: 如何确认使用的是真实API？
A: 
1. 检查后端启动日志，应该显示 `"mode": "database"`
2. 访问 `http://localhost:8000/` 查看API状态
3. 前端Network面板确认请求发送到正确的API端点

### Q: 如果仍然显示Mock数据怎么办？
A:
1. 确认环境变量 `API_MODE=database` 已设置
2. 重启后端API服务
3. 清除浏览器缓存
4. 检查是否有其他环境变量覆盖设置

### Q: 数据库连接失败怎么办？
A:
1. 检查MongoDB是否运行
2. 检查数据库连接配置
3. 查看后端错误日志

## 环境变量说明

| 变量名 | 默认值 | 说明 |
|--------|--------|------|
| API_MODE | mock | API模式：mock 或 database |
| REACT_APP_API_BASE_URL | http://localhost:8000/api | 前端API基础URL |

## 启动脚本示例

创建 `start_real_api.bat` 文件：
```batch
@echo off
echo 启动TAWA真实API模式...

REM 激活虚拟环境
cd /d D:\File\AI
call TAWAenv\Scripts\activate

REM 设置API模式
set API_MODE=database

REM 切换到项目目录
cd /d D:\File\AI\TAWA-main

REM 启动API
echo 启动后端API (Database模式)...
python run_api.py

pause
```

创建 `start_frontend.bat` 文件：
```batch
@echo off
echo 启动TAWA前端...

REM 切换到前端目录
cd /d D:\File\AI\TAWA-main\frontend

REM 启动前端开发服务器
echo 启动前端开发服务器...
npm start

pause
```
