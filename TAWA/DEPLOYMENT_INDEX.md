# TAWA 项目部署文档索引

## 📖 文档概览

本索引整合了 TAWA 项目部署所需的所有文档资源。

---

## 🚀 快速开始

**首次部署？从这里开始：**

1. **📋 [DEPLOYMENT_CHECKLIST.txt](DEPLOYMENT_CHECKLIST.txt)** - 快速部署清单（30分钟完成）
   - ⏱️ 预计时间：30-45 分钟
   - 📌 包含每一步的详细命令
   - ✅ 带有检查清单

2. **⚙️ [setup_new_machine.ps1](setup_new_machine.ps1)** - 自动化设置脚本
   - 🤖 自动创建虚拟环境
   - 📦 自动安装依赖
   - ⚡ 节省 15-20 分钟

---

## 📚 完整文档

### 核心部署文档

| 文档 | 用途 | 阅读时间 | 难度 |
|------|------|----------|------|
| **[docs/DEPLOYMENT_GUIDE.md](docs/DEPLOYMENT_GUIDE.md)** | 完整部署指南 | 15分钟 | ⭐⭐ |
| **[DEPLOYMENT_CHECKLIST.txt](DEPLOYMENT_CHECKLIST.txt)** | 快速部署清单 | 5分钟 | ⭐ |
| **[FILE_TRANSFER_GUIDE.txt](FILE_TRANSFER_GUIDE.txt)** | 文件传输指南 | 10分钟 | ⭐ |

### Gmail 配置文档

| 文档 | 用途 | 阅读时间 | 难度 |
|------|------|----------|------|
| **[GMAIL_OAUTH_SETUP_GUIDE.txt](GMAIL_OAUTH_SETUP_GUIDE.txt)** | Gmail OAuth 完整配置 | 15分钟 | ⭐⭐⭐ |
| **[GMAIL_QUICK_REFERENCE.txt](GMAIL_QUICK_REFERENCE.txt)** | Gmail 快速参考 | 3分钟 | ⭐ |
| **[GMAIL_MIGRATION_SUMMARY.md](GMAIL_MIGRATION_SUMMARY.md)** | Gmail 迁移总结 | 5分钟 | ⭐⭐ |
| **[docs/GMAIL_SETUP_GUIDE.md](docs/)** | Gmail 设置指南（如果存在）| 10分钟 | ⭐⭐ |

### 项目文档

| 文档 | 用途 | 阅读时间 |
|------|------|----------|
| **[README.md](README.md)** | 项目说明 | 5分钟 |
| **[最终功能总结.md](最终功能总结.md)** | 功能说明 | 10分钟 |
| **[使用说明_自动化工作流.md](使用说明_自动化工作流.md)** | 使用说明 | 10分钟 |
| **[PATH_CONFIG_SUMMARY.txt](PATH_CONFIG_SUMMARY.txt)** | 路径配置说明 | 5分钟 |

---

## 🎯 按场景选择文档

### 场景 1: 我是新用户，第一次部署

**推荐阅读顺序：**

1. ✅ **[DEPLOYMENT_CHECKLIST.txt](DEPLOYMENT_CHECKLIST.txt)** - 快速了解整体流程
2. ✅ **[FILE_TRANSFER_GUIDE.txt](FILE_TRANSFER_GUIDE.txt)** - 选择合适的文件传输方式
3. ✅ **[setup_new_machine.ps1](setup_new_machine.ps1)** - 运行自动化设置脚本
4. ✅ **[GMAIL_OAUTH_SETUP_GUIDE.txt](GMAIL_OAUTH_SETUP_GUIDE.txt)** - 配置 Gmail
5. ✅ **[docs/DEPLOYMENT_GUIDE.md](docs/DEPLOYMENT_GUIDE.md)** - 遇到问题时查阅

**预计时间：** 1-2 小时

---

### 场景 2: 我只需要配置 Gmail

**推荐阅读：**

1. **快速方案：** [GMAIL_QUICK_REFERENCE.txt](GMAIL_QUICK_REFERENCE.txt)
2. **完整流程：** [GMAIL_OAUTH_SETUP_GUIDE.txt](GMAIL_OAUTH_SETUP_GUIDE.txt)
3. **问题排查：** [docs/DEPLOYMENT_GUIDE.md](docs/DEPLOYMENT_GUIDE.md) → "Gmail OAuth2 配置"章节

**预计时间：** 10-30 分钟

---

### 场景 3: 我需要将项目从电脑 A 转移到电脑 B

**推荐阅读：**

1. **[FILE_TRANSFER_GUIDE.txt](FILE_TRANSFER_GUIDE.txt)** - 选择传输方式
2. **[DEPLOYMENT_CHECKLIST.txt](DEPLOYMENT_CHECKLIST.txt)** - 新电脑设置清单

**预计时间：** 30-60 分钟

---

### 场景 4: 遇到问题，需要故障排除

**查阅：**

- **[docs/DEPLOYMENT_GUIDE.md](docs/DEPLOYMENT_GUIDE.md)** → "常见问题"章节
- **[GMAIL_OAUTH_SETUP_GUIDE.txt](GMAIL_OAUTH_SETUP_GUIDE.txt)** → "常见错误及解决方案"
- **[DEPLOYMENT_CHECKLIST.txt](DEPLOYMENT_CHECKLIST.txt)** → "常见错误及解决"

---

### 场景 5: 我想了解如何使用项目

**推荐阅读：**

1. **[README.md](README.md)** - 项目概述
2. **[使用说明_自动化工作流.md](使用说明_自动化工作流.md)** - 详细使用说明
3. **[最终功能总结.md](最终功能总结.md)** - 功能说明
4. **[快速参考.md](快速参考.md)** - 快速参考

---

## 📋 部署步骤概览

```
┌─────────────────────────────────────────────────────────────────┐
│                         部署流程图                               │
└─────────────────────────────────────────────────────────────────┘

原电脑                                新电脑
  │                                    │
  ├─ 1. 准备文件                        │
  │   └─ 清理不必要的文件               │
  │                                    │
  ├─ 2. 传输文件 ──────────────────────▶ 3. 接收文件
  │   ├─ Git 仓库                       │   └─ 克隆/复制
  │   ├─ U盘                            │
  │   ├─ 网络共享                       │
  │   └─ 压缩包                         │
  │                                    │
  │                                   ├─ 4. 安装 Python
  │                                   │
  │                                   ├─ 5. 创建虚拟环境
  │                                   │   └─ 运行 setup_new_machine.ps1
  │                                   │
  │                                   ├─ 6. 修改配置
  │                                   │   └─ config/config.yml
  │                                   │
  ├─ 7. 提供 credentials.json ────────▶ 8. Gmail OAuth 认证
  │   （或重新创建）                   │   └─ 生成 token.json
  │                                   │
  │                                   ├─ 9. 测试运行
  │                                   │   └─ python main.py --dry-run
  │                                   │
  │                                   └─ 10. 开始使用 ✅
```

---

## 🔧 自动化工具

### PowerShell 脚本

1. **[setup_new_machine.ps1](setup_new_machine.ps1)**
   - 自动创建虚拟环境
   - 自动安装依赖
   - 自动创建必要目录
   - 检查关键文件

**使用方法：**
```powershell
cd D:\Projects\TAWA
.\setup_new_machine.ps1
```

### Python 测试脚本

1. **[test_gmail_integration.py](test_gmail_integration.py)**
   - 测试 Gmail 连接
   - 测试邮件发送
   - 测试附件功能

**使用方法：**
```powershell
python test_gmail_integration.py --to your@email.com
```

2. **[reauthenticate_gmail.py](reauthenticate_gmail.py)**
   - 重新认证 Gmail
   - 刷新 token

**使用方法：**
```powershell
python reauthenticate_gmail.py
```

---

## ✅ 部署检查清单

### 环境准备
- [ ] Python 3.8+ 已安装
- [ ] pip 已安装
- [ ] PowerShell 执行策略已配置

### 文件传输
- [ ] 源代码已复制（src/）
- [ ] 配置文件已复制（config/）
- [ ] credentials.json 已复制
- [ ] 必要目录已创建（data, logs, reports, etc.）

### 环境设置
- [ ] 虚拟环境已创建（.venv）
- [ ] 依赖包已安装（requirements.txt）
- [ ] pywin32 已配置

### 配置修改
- [ ] config.yml 路径已更新
- [ ] 邮件配置已更新

### Gmail 配置
- [ ] credentials.json 已配置
- [ ] OAuth 认证已完成
- [ ] token.json 已生成
- [ ] 测试邮件发送成功

### 验证测试
- [ ] Dry-run 测试通过
- [ ] 基本功能测试通过

---

## 🆘 获取帮助

### 文档内查找

**按主题查找：**

| 主题 | 文档 | 章节 |
|------|------|------|
| Python 安装 | DEPLOYMENT_GUIDE.md | "步骤 2: 安装 Python" |
| 虚拟环境 | DEPLOYMENT_GUIDE.md | "步骤 3: 创建虚拟环境" |
| Gmail OAuth | GMAIL_OAUTH_SETUP_GUIDE.txt | 完整流程 |
| 文件传输 | FILE_TRANSFER_GUIDE.txt | 方法选择 |
| 错误排查 | DEPLOYMENT_GUIDE.md | "常见问题" |

### 快速命令参考

```powershell
# 激活虚拟环境
.\.venv\Scripts\Activate.ps1

# 安装依赖
pip install -r requirements.txt

# 配置 pywin32
python .venv/Scripts/pywin32_postinstall.py -install

# Gmail 认证
python test_gmail_integration.py --to your@email.com

# 测试运行
python main.py --dry-run

# 正式运行
python main.py
```

---

## 📊 文档统计

| 类型 | 数量 | 总字数（估计）|
|------|------|--------------|
| 部署文档 | 4 | ~8,000 |
| Gmail 文档 | 4 | ~6,000 |
| 项目文档 | 10+ | ~15,000 |
| 自动化脚本 | 3 | - |
| **总计** | **20+** | **~30,000** |

---

## 🔄 文档更新

| 日期 | 文档 | 变更 |
|------|------|------|
| 2025-10-15 | 全部部署文档 | 初始创建 |
| 2025-01-09 | PATH_CONFIG_SUMMARY.txt | LT12 集成 |
| 2025-01-XX | GMAIL_MIGRATION_SUMMARY.md | Gmail 集成 |

---

## 📝 文档贡献

如果发现文档问题或有改进建议：

1. 记录问题（哪里不清楚？）
2. 提供反馈
3. 建议改进

---

## 🎓 学习路径

**初学者路径（3-4 小时）：**

```
1. README.md（了解项目）
   ↓
2. DEPLOYMENT_CHECKLIST.txt（快速部署）
   ↓
3. 运行 setup_new_machine.ps1
   ↓
4. GMAIL_OAUTH_SETUP_GUIDE.txt（配置邮件）
   ↓
5. 使用说明_自动化工作流.md（学习使用）
```

**进阶路径（1-2 小时）：**

```
1. 最终功能总结.md（深入了解功能）
   ↓
2. PATH_CONFIG_SUMMARY.txt（理解配置）
   ↓
3. 阅读源代码（src/）
```

---

## 🔗 外部资源

### Python
- **官方下载**: https://www.python.org/downloads/
- **虚拟环境文档**: https://docs.python.org/3/library/venv.html

### Google Cloud / Gmail API
- **Google Cloud Console**: https://console.cloud.google.com
- **Gmail API 文档**: https://developers.google.com/gmail/api
- **Python 快速开始**: https://developers.google.com/gmail/api/quickstart/python

### Git
- **Git 下载**: https://git-scm.com/downloads
- **GitHub**: https://github.com
- **Gitee（国内）**: https://gitee.com

### 工具
- **7-Zip**: https://www.7-zip.org/
- **VS Code**: https://code.visualstudio.com/

---

## 📞 技术支持

**遇到问题时的步骤：**

1. **查阅相关文档** - 使用本索引快速定位
2. **检查"常见问题"** - 每个文档都有故障排除章节
3. **运行诊断命令** - 使用测试脚本验证配置
4. **查看日志** - 检查 logs/ 目录下的错误日志

---

**最后更新**: 2025-10-15  
**版本**: 1.0  
**维护者**: TAWA 项目组

---

## 🌟 快速链接

- [📋 部署清单](DEPLOYMENT_CHECKLIST.txt) - 最常用
- [📖 完整指南](docs/DEPLOYMENT_GUIDE.md) - 最详细
- [📧 Gmail 配置](GMAIL_OAUTH_SETUP_GUIDE.txt) - Gmail 专用
- [📁 文件传输](FILE_TRANSFER_GUIDE.txt) - 传输指南
- [⚙️ 自动设置](setup_new_machine.ps1) - 一键设置

---

*提示：建议将此文档添加到浏览器书签，方便随时查阅。*


