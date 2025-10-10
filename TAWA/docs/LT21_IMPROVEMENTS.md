# LT21 服务改进总结

## 改进内容

根据用户反馈，对 `services/lt21.py` 进行了以下关键改进：

### 1. 增加"进入后再读"的等待机制

**问题**: 在 LT21 里输入 TANUM / TAPOS / LGNUM 之后，必须回车一次，并且等到 LTAP-VBELN 和 LTAP-POSNR 出现在屏幕上再读取。否则就是空。

**解决方案**:
- 添加了 `wait_for_element_exists()` 函数，支持轮询检查控件存在性
- 在进入 LT21 后等待 `LTAK-TANUM` 控件出现，确保进入成功
- 在发送回车后等待 `LTAP-VBELN` 和 `LTAP-POSNR` 控件出现，确保数据加载完成
- 支持自定义等待时间和检查间隔

```python
def wait_for_element_exists(session, element_path: str, max_wait_seconds: int = 5, check_interval: float = 0.5) -> bool:
    """等待指定控件存在"""
    start_time = time.time()
    
    while time.time() - start_time < max_wait_seconds:
        try:
            element = session.FindById(element_path)
            if hasattr(element, 'text') and element.text.strip():
                return True
        except Exception:
            pass
        
        time.sleep(check_interval)
    
    return False
```

### 2. 校正字段路径

**问题**: 不同系统可能控件ID略有不同，需要确保使用正确的路径。

**解决方案**:
- 确认使用正确的控件ID：
  - `LTAK-TANUM` (TO号)
  - `RL03T-TAPOS` (TO项目号)
  - `LTAK-LGNUM` (仓库)
  - `LTAP-VBELN` (OB号) - 修正了原来的 `RL03T-VBELN`
  - `LTAP-POSNR` (OB行号) - 修正了原来的 `RL03T-POSNR`

### 3. 清洗数字格式

**问题**: Excel中的数字经常带有小数、逗号、空格或科学计数法，SAP字段不认。

**解决方案**:
- 添加了 `clean_number_format()` 函数
- 处理各种数字格式问题：
  - 移除千位分隔符（逗号）
  - 处理小数点和小数部分
  - 去除前后空格
  - 处理科学计数法
  - 转换为整数格式

```python
def clean_number_format(value: str) -> str:
    """清洗数字格式，处理Excel中的小数、逗号、空格、科学计数法等问题"""
    if not value or str(value).strip() == '':
        return ''
    
    try:
        clean_value = str(value).strip()
        clean_value = clean_value.replace(',', '')  # 移除逗号
        decimal_value = Decimal(clean_value)
        int_value = int(decimal_value)  # 转换为整数
        return str(int_value)
    except Exception as e:
        print(f"[WARNING] Failed to clean number format '{value}': {e}")
        return str(value).strip()
```

### 4. 增强错误处理和日志

**改进**:
- 更详细的错误信息，包含原始值和清洗后的值
- 区分不同类型的错误（UI_TIMEOUT, DN_NOT_FOUND, DN_EMPTY, DN_READ_ERROR）
- 验证获取到的值不为空
- 提供调试信息帮助排查问题

## 使用建议

### 1. 单步烟测
建议手动测试一条记录：
1. 填 TO、TO item、LGNUM=SC1 → 回车
2. 看界面是否真的出现 VBELN / POSNR 文本框并填了值
3. 若出现但代码还是空：80% 是时序问题，再加等待
4. 若界面都不出现：控件路径或流程顺序不同，按录制的ID改代码

### 2. 脚本录制器确认
使用SAP的脚本录制器在LT21上录制一次这5个控件，确认ID与代码一致：
- LTAK-TANUM
- RL03T-TAPOS  
- LTAK-LGNUM
- LTAP-VBELN
- LTAP-POSNR

### 3. 调整等待时间
根据系统响应速度调整等待时间：
- `max_wait_seconds`: 最大等待时间（默认5秒）
- `check_interval`: 检查间隔（默认0.5秒）

## 代码示例

```python
from services.lt21 import get_dn_item_by_to

# 测试各种数字格式
result1 = get_dn_item_by_to("123", "1", "SC1")
result2 = get_dn_item_by_to("123.0", "1.0", "SC1") 
result3 = get_dn_item_by_to("1,234", "10", "SC1")
result4 = get_dn_item_by_to(" 456 ", " 2 ", "SC1")

print(result1)  # 应该成功获取DN信息
```

## 主要改进点总结

1. ✅ **等待机制**: 添加了控件存在性检查，确保数据加载完成后再读取
2. ✅ **字段路径**: 校正了控件ID，使用正确的LTAP-VBELN和LTAP-POSNR
3. ✅ **数字格式**: 清洗Excel中的各种数字格式问题
4. ✅ **错误处理**: 增强错误信息和调试能力
5. ✅ **代码质量**: 添加了详细的文档和注释
6. ✅ **轮询等待**: 按照用户建议添加了轮询等待机制，确保界面有时间刷新
7. ✅ **备用路径**: 添加了备用字段ID检查，自动尝试不同的控件路径
8. ✅ **调试输出**: 添加了详细的调试信息，帮助排查问题

## 最新改进（基于用户手动确认）

### 轮询等待机制
根据用户建议，在调用 `VBELN.Text` 前添加了轮询等待：

```python
def wait_for_field_content(session, field_path: str, max_attempts: int = 10, interval: float = 0.5) -> bool:
    """轮询等待字段有内容（按照用户建议的方式）"""
    for attempt in range(max_attempts):
        try:
            element = session.FindById(field_path)
            if element.Text.strip():
                return True
        except Exception:
            pass
        
        if attempt < max_attempts - 1:
            time.sleep(interval)
    
    return False
```

### 备用字段ID检查
添加了自动检查备用控件路径的功能：

```python
def check_alternative_field_ids(session, base_path: str) -> str:
    """检查备用的字段ID（用于调试控件路径问题）"""
    alternative_paths = [
        base_path,
        base_path.replace('LTAP-VBELN', 'RL03T-VBELN'),
        base_path.replace('LTAP-POSNR', 'RL03T-POSNR'),
        base_path.replace('txt', 'ctxt'),
        base_path.replace('usr/', 'usr/subSUB_AREA:SAPLTOAS:0100/'),
    ]
    
    for path in alternative_paths:
        try:
            element = session.FindById(path)
            if hasattr(element, 'Text'):
                return path
        except Exception:
            continue
    
    return base_path
```

### 关键改进流程
1. **进入LT21** → 等待 `LTAK-TANUM` 控件出现
2. **填写信息** → TO号、TO项目号、仓库
3. **发送回车** → `sendVKey(0)`
4. **轮询等待** → 检查 `LTAP-VBELN` 和 `LTAP-POSNR` 有内容
5. **额外等待** → 1秒固定等待确保界面完全刷新
6. **读取数据** → 获取最终的DN号和项目号

这些改进应该能解决大部分LT21读取DN为空的问题，特别是时序和数字格式问题。建议使用SAP GUI Script Recording确认实际的控件ID。

## 最新功能：LT21→VL02N 双路径跳转

### 实现原理
根据VBA代码分析（`D:\File\AI\TAWA\data\inbox\Module1.bas`），实现了与VBA一致的双路径跳转机制：

#### 首选路径（与VBA一致）
```python
# VBELN字段设焦点 → F2 → 等待弹窗
vbeln_element = find_safe(session, 'wnd[0]/usr/txtLTAP-VBELN')
vbeln_element.SetFocus()
vbeln_element.caretPosition = 4
session.FindById('wnd[0]').sendVKey(2)  # F2

# 等待弹窗出现（wnd[1]）
popup_appeared = wait_for_element_exists(session, 'wnd[1]', max_wait_seconds=3)

if popup_appeared:
    # 查找RV50A-POSNR字段
    posnr_element = find_safe(session, 'wnd[1]/usr/ctxtRV50A-POSNR')
    posnr_element.text = posnr
    session.FindById('wnd[1]').sendVKey(0)  # Enter
```

#### 备用路径
```python
# 直接 /nVL02N 输入交货号
enter_tcode(session, "VL02N")
vbeln_field = find_safe(session, 'wnd[0]/usr/ctxtLIKP-VBELN')
vbeln_field.text = vbeln
session.FindById('wnd[0]').sendVKey(0)  # Enter
```

### 关键特性
1. **存在性判断**: 任何一步都不直接假定控件存在，先检查再操作
2. **等待机制**: 使用 `wait_for_element_exists()` 等待弹窗出现
3. **不依赖toolbar编号**: 避免硬编码toolbar按钮编号
4. **双路径容错**: 首选路径失败时自动切换到备用路径
5. **一体化流程**: `get_dn_and_jump_to_vl02n()` 函数实现完整流程

### 使用示例
```python
from services.lt21 import get_dn_and_jump_to_vl02n

# 一体化流程：获取DN并从LT21跳转到VL02N
result = get_dn_and_jump_to_vl02n("2611962", "3", "SC1")

if result["success"]:
    print(f"Found DN: {result['ob']}, Item: {result['posnr']}")
    print(f"Jump result: {result['jump_message']}")
else:
    print(f"Error: {result['message']}")
```

### VBA代码对应关系
基于 `D:\File\AI\TAWA\data\inbox\Module1.bas` 的代码对应关系：

| VBA操作 | Python实现 |
|---------|-------------|
| `Session.findById("wnd[0]/usr/txtLTAP-VBELN").SetFocus()` | `vbeln_element.SetFocus()` |
| `Session.findById("wnd[0]/usr/txtLTAP-VBELN").caretPosition = 4` | `vbeln_element.caretPosition = 4` |
| `Session.findById("wnd[0]").sendVKey 2` | `session.FindById('wnd[0]').sendVKey(2)` |
| `Session.findById("wnd[1]/usr/ctxtRV50A-POSNR").Text = posnr` | `posnr_element.text = posnr` |
| `Session.findById("wnd[0]/tbar[0]/okcd").Text = "/nvl02n"` | `enter_tcode(session, "VL02N")` |

这个实现完全基于 `D:\File\AI\TAWA\data\inbox\Module1.bas` 的VBA代码逻辑，确保了与现有流程的兼容性。
