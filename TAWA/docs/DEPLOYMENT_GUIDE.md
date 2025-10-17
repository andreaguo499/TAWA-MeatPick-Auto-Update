# TAWA 项目部署指南

## 📋 目录
1. [系统要求](#系统要求)
2. [部署前准备](#部署前准备)
3. [详细部署步骤](#详细部署步骤)
4. [Gmail OAuth2 配置](#gmail-oauth2-配置)
5. [配置文件设置](#配置文件设置)
6. [验证部署](#验证部署)
7. [常见问题](#常见问题)

---

## 系统要求

### 硬件要求
- **内存**: 至少 4GB RAM
- **磁盘空间**: 至少 2GB 可用空间
- **处理器**: 任意现代处理器

### 软件要求
- **操作系统**: Windows 10/11 (项目使用了 `pywin32` 库)
- **Python版本**: Python 3.8 或更高版本
- **SAP GUI**: 如果需要自动化SAP操作
- **浏览器**: Chrome, Firefox, 或 Edge（用于 Gmail OAuth 认证）

---

## 部署前准备

### 1. 文件准备清单

需要从原电脑复制以下文件和文件夹：

```
TAWA/
├── src/                    # ✅ 必需 - 源代码目录
├── config/                 # ✅ 必需 - 配置文件
│   ├── config.yml         # ⚠️  需要修改路径
│   └── column_map.yml     # ✅ 直接复制
├── scripts/               # ✅ 必需 - 脚本文件
├── data/                  # ✅ 必需 - 数据目录（复制结构，不复制具体数据）
│   ├── inbox/            # 📁 创建空目录
│   └── processed/        # 📁 创建空目录
├── logs/                  # 📁 创建空目录
├── reports/               # 📁 创建空目录
├── temp/                  # 📁 创建空目录
├── state/                 # 📁 创建空目录
├── backups/               # 📁 创建空目录
├── docs/                  # ✅ 建议复制 - 文档
├── examples/              # ✅ 建议复制 - 示例
├── tests/                 # ✅ 建议复制 - 测试文件
├── main.py               # ✅ 必需
├── requirements.txt       # ✅ 必需
├── .gitignore            # ✅ 建议复制
├── README.md             # ✅ 建议复制
└── credentials.json       # 🔐 敏感文件 - Gmail OAuth（见下文说明）
```

**⚠️ 不要复制的文件/目录：**
```
❌ .venv/           # 虚拟环境（在新电脑重新创建）
❌ __pycache__/     # Python缓存（自动生成）
❌ token.json       # Gmail令牌（首次运行时重新生成）
❌ state/*.json     # 运行状态文件（可选）
❌ logs/*.csv       # 日志文件（可选）
❌ reports/*.xlsx   # 报告文件（可选）
```

---

## 详细部署步骤

### 步骤 1: 复制项目文件

**方法 A: 使用 Git（推荐）**
```powershell
# 在新电脑上选择一个目录，例如 D:\Projects\
cd D:\Projects\
git clone <你的仓库地址>
cd TAWA
```

**方法 B: 手动复制**
1. 在新电脑上创建项目目录，例如：`D:\Projects\TAWA`
2. 将上述"文件准备清单"中标记 ✅ 的文件和目录复制到新目录
3. 创建空目录（标记 📁 的）

### 步骤 2: 安装 Python

1. 下载 Python 3.8+ 从 [python.org](https://www.python.org/downloads/)
2. 安装时勾选：
   - ✅ "Add Python to PATH"
   - ✅ "Install pip"
3. 验证安装：
```powershell
python --version    # 应该显示 Python 3.x.x
pip --version       # 应该显示 pip 版本
```

### 步骤 3: 创建虚拟环境

```powershell
# 进入项目目录
cd D:\Projects\TAWA

# 创建虚拟环境
python -m venv .venv

# 激活虚拟环境
.\.venv\Scripts\Activate.ps1

# 如果遇到执行策略错误，运行：
Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser
```

**激活成功的标志**: 命令提示符前会显示 `(.venv)`

### 步骤 4: 安装依赖包

```powershell
# 确保虚拟环境已激活（提示符有 .venv）
pip install --upgrade pip

# 安装项目依赖
pip install -r requirements.txt

# 验证安装
pip list
```

**应该看到以下包**:
- pandas >= 2.0.0
- pyyaml >= 6.0
- openpyxl >= 3.0.0
- pywin32 >= 306
- google-auth >= 2.23.0
- google-auth-oauthlib >= 1.1.0
- google-api-python-client >= 2.100.0

### 步骤 5: 配置 pywin32

```powershell
# 安装 pywin32 的后处理脚本
python .venv/Scripts/pywin32_postinstall.py -install
```

---

## Gmail OAuth2 配置

### 选项 A: 复用现有凭证（快速）

如果原电脑有 `credentials.json`：

1. **复制 credentials.json**
   ```powershell
   # 从原电脑复制 credentials.json 到新电脑的项目根目录
   D:\Projects\TAWA\credentials.json
   ```

2. **首次运行认证**
   ```powershell
   python test_gmail_integration.py --to your.email@example.com
   ```
   - 浏览器会自动打开
   - 登录 Google 账号
   - 授权应用访问
   - 完成后会自动生成 `token.json`

### 选项 B: 创建新的 OAuth 凭证（完整流程）

如果原电脑没有 `credentials.json` 或需要重新创建：

#### 1. 创建 Google Cloud 项目

1. 访问 [Google Cloud Console](https://console.cloud.google.com)
2. 点击项目选择器（左上角）→ "新建项目"
3. 项目名称：例如 "TAWA Email"
4. 点击"创建"

#### 2. 启用 Gmail API

1. 在项目中，导航到：**APIs & Services → Enabled APIs & services**
2. 点击 **+ ENABLE APIS AND SERVICES**
3. 搜索 "Gmail API"
4. 点击"启用"

#### 3. 配置 OAuth 同意屏幕

1. 导航到：**APIs & Services → OAuth consent screen**
2. 选择 **External** 用户类型
3. 填写应用信息：
   - App name: TAWA Email Integration
   - User support email: 你的邮箱
   - Developer contact: 你的邮箱
4. 点击"保存并继续"

5. **添加范围（Scopes）**：
   点击 "ADD OR REMOVE SCOPES"，添加：
   - `https://www.googleapis.com/auth/gmail.modify`
   - `https://www.googleapis.com/auth/gmail.send`
   - 点击"更新"

6. **添加测试用户**：
   - 点击 "ADD USERS"
   - 添加将要使用的 Google 账号邮箱
   - 点击"添加"

7. 点击"保存并继续" → "返回到控制台"

#### 4. 创建 OAuth 客户端 ID

1. 导航到：**APIs & Services → Credentials**
2. 点击 **+ CREATE CREDENTIALS → OAuth client ID**
3. 应用类型选择：**Desktop app**
4. 名称：TAWA Desktop Client
5. 点击"创建"
6. **下载 JSON**：
   - 点击下载图标
   - 将文件重命名为 `credentials.json`
   - 保存到项目根目录：`D:\Projects\TAWA\credentials.json`

#### 5. 首次认证

```powershell
# 在项目目录中运行
python test_gmail_integration.py --to your.email@example.com
```

- 浏览器自动打开 Google 登录页
- 登录你添加为测试用户的账号
- 授权应用访问 Gmail
- 完成后返回终端，会显示"认证成功"
- 自动生成 `token.json` 文件

---

## 配置文件设置

### 1. 修改 config/config.yml

根据新电脑的实际路径修改配置：

```yaml
# 环境设置
env: ECQ  # 或 PRD, DEV 等

warehouse_default: "SC1"  # 根据实际情况修改

# 数据输入配置
data:
  inbox_excel: "data/inbox/OCR for Picking New.xlsm"
  inbox_csv_backup: "data/inbox/OCR_for_Picking_New.csv"

# 日志配置（⚠️ 需要修改为新电脑的路径）
logging:
  run_log: "D:/Projects/TAWA/logs/ecq_run_log_backup.csv"  # 改为新路径
  status_json: "reports/ecq_sap_status.json"
  error_log: "logs/errors.log"

# Excel路径配置
excel:
  input_path: "data/inbox/OCR for Picking New.xlsm"
  ls26_export_path: ""

# SAP配置
tcode_confirm: "LT11"

# 运行保护设置
guards:
  dry_run: false
  force_vl02n: false

run_improved_vl02n: false

# 路径配置（相对路径，无需修改）
paths:
  logs_dir: "logs"
  state_dir: "state"
  reports_dir: "reports"

# 邮件配置
email:
  enabled: true
  provider: "gmail"  # 或 "outlook"
  to_addrs: "recipient@example.com"  # 改为实际收件人
  cc_addrs: null
  from_addr: "your.email@gmail.com"  # 改为你的Gmail地址
  
  # Gmail OAuth2
  gmail_credentials: "credentials.json"
  gmail_token: "token.json"
```

### 2. 验证配置文件

```powershell
# 检查配置语法
python -c "import yaml; yaml.safe_load(open('config/config.yml'))"

# 应该没有输出错误
```

---

## 验证部署

### 1. 测试 Gmail 集成

```powershell
# 测试邮件发送
python test_gmail_integration.py --to your.email@example.com

# 预期输出：
# ✅ Gmail authentication successful
# ✅ Test email sent successfully
# ✅ Email with attachment sent successfully
```

### 2. 测试基本功能

```powershell
# Dry-run 模式（不执行实际操作）
python main.py --dry-run

# 或者使用 orchestrator_legacy
python src/orchestrator_legacy/main.py --dry-run
```

### 3. 检查目录结构

```powershell
# 验证所有必需目录存在
dir data\inbox
dir logs
dir reports
dir state
dir temp
```

---

## 常见问题

### Q1: 虚拟环境激活失败

**错误**: `无法加载文件 .venv\Scripts\Activate.ps1，因为在此系统上禁止运行脚本`

**解决**:
```powershell
Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser
```

### Q2: pywin32 安装失败

**解决**:
```powershell
# 卸载重装
pip uninstall pywin32
pip install pywin32==306
python .venv/Scripts/pywin32_postinstall.py -install
```

### Q3: Gmail 认证失败

**错误**: "This app's request is invalid"

**解决**:
1. 检查是否在 Google Cloud Console 添加了测试用户
2. 检查 OAuth 同意屏幕是否配置正确
3. 删除 `token.json`，重新运行认证

### Q4: credentials.json 不存在

**解决**: 按照 [Gmail OAuth2 配置](#gmail-oauth2-配置) 部分重新创建

### Q5: 导入错误（Import Error）

**解决**:
```powershell
# 确保虚拟环境已激活
.\.venv\Scripts\Activate.ps1

# 重新安装依赖
pip install -r requirements.txt
```

### Q6: 路径错误

**解决**: 检查 `config/config.yml` 中的所有绝对路径，确保指向新电脑的实际路径

---

## 部署检查清单

部署完成后，请检查以下项目：

```
□ Python 3.8+ 已安装
□ 虚拟环境 .venv 已创建
□ 所有依赖包已安装（pip list 验证）
□ pywin32 后处理脚本已运行
□ 项目目录结构完整
□ credentials.json 已配置
□ token.json 已生成（首次认证后）
□ config/config.yml 路径已更新
□ Gmail 测试邮件发送成功
□ 基本功能 dry-run 测试通过
□ 所有必需目录已创建（logs, reports, state, temp）
```

---

## 快速命令参考

```powershell
# 激活虚拟环境
.\.venv\Scripts\Activate.ps1

# 运行主程序（dry-run）
python main.py --dry-run

# 运行主程序（正式）
python main.py

# 测试 Gmail
python test_gmail_integration.py

# 重新认证 Gmail
python reauthenticate_gmail.py

# 查看帮助
python main.py --help
```

---

## 技术支持

如遇到问题，请查看以下文档：

- **Gmail 集成**: `docs/GMAIL_SETUP_GUIDE.md`
- **快速开始**: `docs/GMAIL_QUICK_START.md`
- **路径配置**: `PATH_CONFIG_SUMMARY.txt`
- **使用说明**: `使用说明_自动化工作流.md`

---

**最后更新**: 2025-10-15
**版本**: 1.0


