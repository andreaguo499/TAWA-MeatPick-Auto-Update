# MongoDB 安装指南

## 📋 目录
1. [方案选择](#方案选择)
2. [方案 A: 本地安装 MongoDB（Windows）](#方案-a-本地安装-mongodb-windows)
3. [方案 B: 使用 MongoDB Atlas（云端）](#方案-b-使用-mongodb-atlas-云端)
4. [验证安装](#验证安装)
5. [常见问题](#常见问题)

---

## 方案选择

### 🏠 方案 A: 本地安装
**适用场景**:
- ✅ 开发和测试环境
- ✅ 需要完全离线工作
- ✅ 数据量较小（< 1GB）
- ✅ 学习和实验

**优点**: 免费、快速、不需要网络
**缺点**: 需要自己维护、备份

---

### ☁️ 方案 B: MongoDB Atlas（云端）
**适用场景**:
- ✅ 生产环境（推荐）
- ✅ 多人协作
- ✅ 需要自动备份
- ✅ 不想管理数据库

**优点**: 免费套餐、自动备份、高可用
**缺点**: 需要稳定的网络连接

---

## 方案 A: 本地安装 MongoDB (Windows)

### 第一步：下载 MongoDB

1. 访问 MongoDB 官网下载页面：
   ```
   https://www.mongodb.com/try/download/community
   ```

2. 选择以下配置：
   - **Version**: 最新版本（例如 7.0.x 或 8.0.x）
   - **Platform**: Windows
   - **Package**: MSI 安装包
   
3. 点击 **Download** 按钮下载

### 第二步：安装 MongoDB

1. **双击运行** 下载的 `.msi` 安装文件

2. 在安装向导中：
   
   **欢迎界面**
   - 点击 `Next`

   **许可协议**
   - 勾选 `I accept the terms in the License Agreement`
   - 点击 `Next`

   **选择安装类型**
   - 选择 **`Complete`** (完整安装，推荐)
   - 点击 `Next`

   **服务配置（重要！）**
   - ✅ 勾选 **`Install MongoDB as a Service`** (作为服务安装)
   - Service Name: `MongoDB` (保持默认)
   - Data Directory: 保持默认路径
   - Log Directory: 保持默认路径
   - ✅ 勾选 **`Run service as Network Service user`**
   - 点击 `Next`

   **MongoDB Compass**
   - ✅ 勾选 `Install MongoDB Compass` (可选，图形界面工具)
   - 点击 `Next`

   **开始安装**
   - 点击 `Install`
   - 等待安装完成（约 3-5 分钟）

3. 安装完成后点击 `Finish`

### 第三步：配置环境变量

MongoDB 安装后需要将其添加到系统 PATH，以便在命令行中使用。

#### 方法 1: 自动添加（推荐）

运行以下 PowerShell 命令（以管理员身份）：

```powershell
# 查找 MongoDB 安装路径
$mongoPath = "C:\Program Files\MongoDB\Server\7.0\bin"

# 如果是其他版本，修改上面的路径，或使用以下命令查找
Get-ChildItem "C:\Program Files\MongoDB\Server" -Directory | Select-Object Name

# 添加到 PATH
[Environment]::SetEnvironmentVariable(
    "Path",
    [Environment]::GetEnvironmentVariable("Path", "Machine") + ";$mongoPath",
    "Machine"
)

Write-Host "MongoDB 已添加到 PATH，请重启命令提示符" -ForegroundColor Green
```

#### 方法 2: 手动添加

1. **打开环境变量设置**
   - 右键 `此电脑` → `属性`
   - 点击 `高级系统设置`
   - 点击 `环境变量` 按钮

2. **编辑 PATH**
   - 在 `系统变量` 区域找到 `Path`
   - 点击 `编辑`
   - 点击 `新建`

3. **添加 MongoDB 路径**
   - 输入 MongoDB 的 bin 目录路径：
   ```
   C:\Program Files\MongoDB\Server\7.0\bin
   ```
   - 注意：如果版本不是 7.0，修改为实际版本号

4. **保存设置**
   - 点击 `确定` → `确定` → `确定`

5. **重启命令提示符**
   - 关闭所有命令行窗口
   - 重新打开新的命令提示符

### 第四步：验证安装

1. **检查 MongoDB 服务是否运行**

打开命令提示符，运行：
```cmd
sc query MongoDB
```

应该看到：
```
STATE              : 4  RUNNING
```

如果服务未运行，启动服务：
```cmd
net start MongoDB
```

2. **测试 MongoDB Shell**

安装 MongoDB Shell (mongosh)：

MongoDB 7.0+ 版本需要单独安装 mongosh。

**下载 mongosh**:
```
https://www.mongodb.com/try/download/shell
```

或者使用命令安装：
```cmd
# 使用 winget (Windows 11)
winget install MongoDB.Shell

# 或使用 choco (如果已安装 Chocolatey)
choco install mongosh
```

**测试连接**:
```cmd
mongosh
```

如果成功连接，会看到：
```
Current Mongosh Log ID: ...
Connecting to:          mongodb://127.0.0.1:27017/...
Using MongoDB:          7.0.x
Using Mongosh:          2.x.x
```

3. **创建测试数据库**

在 mongosh 中运行：
```javascript
// 使用测试数据库
use test_db

// 插入测试数据
db.test_collection.insertOne({ name: "test", value: 123 })

// 查询数据
db.test_collection.find()

// 应该显示插入的数据

// 退出
exit
```

### 第五步：配置 TAWA 项目

在 TAWA 项目的 `.env` 文件中设置：

```env
# 本地 MongoDB 配置
MONGO_URL=mongodb://localhost:27017/
DATABASE_NAME=tawa_workflow_system
```

---

## 方案 B: 使用 MongoDB Atlas (云端)

### 第一步：注册 MongoDB Atlas 账号

1. 访问 MongoDB Atlas：
   ```
   https://www.mongodb.com/cloud/atlas/register
   ```

2. 选择注册方式：
   - 使用 Google 账号（推荐，最快）
   - 或填写邮箱、密码注册

3. 完成注册验证

### 第二步：创建免费集群

1. **选择部署类型**
   - 选择 **`Create a deployment`**
   - 选择 **`M0 Free`** (免费套餐)

2. **配置集群**
   - **Cloud Provider**: 选择 `AWS` 或 `Google Cloud`
   - **Region**: 选择离你最近的区域
     - 中国用户推荐：`Singapore (ap-southeast-1)` 或 `Tokyo (ap-northeast-1)`
   - **Cluster Name**: 保持默认或输入 `TAWA-Cluster`

3. **点击 Create Deployment**
   - 等待集群创建（约 1-3 分钟）

### 第三步：配置数据库访问

1. **创建数据库用户**
   
   在弹出的对话框中：
   - **Username**: 输入用户名（例如 `tawa_user`）
   - **Password**: 输入强密码，并**保存好密码**
   - 或点击 `Autogenerate Secure Password`（系统生成密码）
   - 点击 `Create Database User`

2. **配置网络访问**
   
   在 Network Access 设置中：
   - 选择 **`Add IP Address`**
   - 选择 **`Allow Access from Anywhere`** (0.0.0.0/0)
     - 或者只添加你的当前 IP（更安全）
   - 点击 `Confirm`

### 第四步：获取连接字符串

1. **返回 Database 页面**
   - 点击左侧菜单 `Database`
   - 找到你创建的集群

2. **点击 Connect 按钮**
   - 在集群卡片上点击 `Connect`

3. **选择连接方式**
   - 选择 **`Drivers`** (应用程序连接)
   - Driver: 选择 `Python`
   - Version: 选择最新版本

4. **复制连接字符串**
   
   会看到类似这样的连接字符串：
   ```
   mongodb+srv://tawa_user:<password>@tawa-cluster.xxxxx.mongodb.net/?retryWrites=true&w=majority
   ```

5. **替换密码**
   - 将 `<password>` 替换为你在步骤 3 中创建的密码
   - 例如：
   ```
   mongodb+srv://tawa_user:MySecurePassword123@tawa-cluster.xxxxx.mongodb.net/?retryWrites=true&w=majority
   ```

### 第五步：配置 TAWA 项目

在 TAWA 项目的 `.env` 文件中设置：

```env
# MongoDB Atlas 云端配置
MONGO_URL=mongodb+srv://tawa_user:你的密码@tawa-cluster.xxxxx.mongodb.net/?retryWrites=true&w=majority
DATABASE_NAME=tawa_workflow_system
```

**重要提示**:
- ⚠️ 确保密码没有特殊字符，或者使用 URL 编码
- ⚠️ 不要在密码中使用 `@`, `#`, `%` 等符号
- ⚠️ 如果有特殊字符，使用 URL 编码（例如 `@` → `%40`）

### 第六步：测试连接

运行 TAWA 项目的检查脚本：
```bash
python check_api_mode.py
```

应该显示：
```
✓ MongoDB连接成功
✓ 数据库可用
```

---

## 验证安装

### 方法 1: 使用 TAWA 检查脚本

```bash
# 快速检查
check_deployment.bat

# 详细检查
python check_deployment.py

# 专门检查 MongoDB 连接
python check_api_mode.py
```

### 方法 2: 使用 Python 脚本测试

创建测试文件 `test_mongodb.py`：

```python
from pymongo import MongoClient
import os
from dotenv import load_dotenv

# 加载环境变量
load_dotenv()

try:
    # 读取配置
    mongo_url = os.getenv("MONGO_URL")
    database_name = os.getenv("DATABASE_NAME")
    
    print(f"尝试连接到: {mongo_url}")
    print(f"数据库名称: {database_name}")
    
    # 连接 MongoDB
    client = MongoClient(mongo_url, serverSelectionTimeoutMS=5000)
    
    # 测试连接
    client.admin.command('ping')
    print("✓ MongoDB 连接成功！")
    
    # 列出数据库
    db_list = client.list_database_names()
    print(f"可用的数据库: {db_list}")
    
    # 访问项目数据库
    db = client[database_name]
    print(f"✓ 数据库 '{database_name}' 可用")
    
    # 测试写入
    test_collection = db.test_collection
    result = test_collection.insert_one({"test": "data", "timestamp": "2025-01-14"})
    print(f"✓ 测试写入成功，ID: {result.inserted_id}")
    
    # 测试读取
    doc = test_collection.find_one({"test": "data"})
    print(f"✓ 测试读取成功: {doc}")
    
    # 清理测试数据
    test_collection.delete_one({"test": "data"})
    print("✓ 测试数据已清理")
    
    print("\n🎉 所有测试通过！MongoDB 配置正确。")
    
except Exception as e:
    print(f"❌ 连接失败: {str(e)}")
    print("\n请检查:")
    print("1. MongoDB 服务是否运行 (本地安装)")
    print("2. .env 文件中的 MONGO_URL 是否正确")
    print("3. 网络连接是否正常 (Atlas)")
    print("4. 用户名和密码是否正确")
```

运行测试：
```bash
python test_mongodb.py
```

---

## 常见问题

### 问题 1: MongoDB 服务无法启动

**错误**: `The MongoDB service failed to start`

**解决方案**:

1. 检查端口占用：
   ```cmd
   netstat -ano | findstr :27017
   ```

2. 如果端口被占用，终止占用进程：
   ```cmd
   taskkill /PID [进程ID] /F
   ```

3. 手动启动服务：
   ```cmd
   net start MongoDB
   ```

4. 如果仍失败，检查日志：
   ```
   C:\Program Files\MongoDB\Server\7.0\log\mongod.log
   ```

### 问题 2: mongosh 命令未找到

**错误**: `'mongosh' is not recognized as an internal or external command`

**解决方案**:

1. 确认 mongosh 已安装：
   ```
   https://www.mongodb.com/try/download/shell
   ```

2. 添加到 PATH：
   ```
   C:\Program Files\mongosh\bin
   ```

3. 或者使用完整路径：
   ```cmd
   "C:\Program Files\mongosh\bin\mongosh.exe"
   ```

### 问题 3: Atlas 连接超时

**错误**: `ServerSelectionTimeoutError`

**解决方案**:

1. 检查网络连接

2. 确认 IP 地址已添加到白名单：
   - Atlas 控制台 → Network Access
   - 添加当前 IP 或 0.0.0.0/0

3. 检查连接字符串格式：
   ```
   mongodb+srv://用户名:密码@集群地址/数据库名?...
   ```

4. 确认用户名和密码正确

### 问题 4: 身份验证失败

**错误**: `Authentication failed`

**解决方案**:

1. 确认用户名和密码正确

2. 密码中有特殊字符，使用 URL 编码：
   - `@` → `%40`
   - `#` → `%23`
   - `%` → `%25`
   - `:` → `%3A`

3. 或者在 Atlas 中重置密码，使用简单密码（仅包含字母和数字）

### 问题 5: 无法创建数据库

**错误**: `not authorized on admin to execute command`

**解决方案**:

1. 确保数据库用户有正确的权限

2. Atlas 中：
   - Database Access → 选择用户
   - Built-in Role: `Atlas admin` 或 `Read and write to any database`

3. 本地 MongoDB：
   ```javascript
   use admin
   db.createUser({
     user: "tawa_admin",
     pwd: "secure_password",
     roles: ["root"]
   })
   ```

---

## 🎯 推荐配置

### 开发/测试环境
```env
# 本地 MongoDB (快速、免费、离线)
MONGO_URL=mongodb://localhost:27017/
DATABASE_NAME=tawa_workflow_system
```

### 生产环境
```env
# MongoDB Atlas (稳定、备份、高可用)
MONGO_URL=mongodb+srv://用户名:密码@集群地址/?retryWrites=true&w=majority
DATABASE_NAME=tawa_workflow_system
```

---

## 📚 更多资源

- MongoDB 官方文档: https://docs.mongodb.com/
- MongoDB Atlas 文档: https://docs.atlas.mongodb.com/
- MongoDB University (免费课程): https://university.mongodb.com/

---

## ✅ 完成检查

安装完成后，确认以下事项：

- [ ] MongoDB 服务正在运行（本地）或 Atlas 集群已创建（云端）
- [ ] mongosh 可以连接到数据库
- [ ] `.env` 文件已正确配置 MONGO_URL
- [ ] `python check_api_mode.py` 显示连接成功
- [ ] 可以创建和查询测试数据

---

**安装完成！继续参考 [快速部署步骤.md](./快速部署步骤.md) 完成 TAWA 系统的其他配置。**



