# OpenClaw + Ollama 控制 Qt 应用指南

## 📋 项目概述

这个项目实现了通过自然语言控制 Qt 通道选择对话框的功能。

**支持的命令示例：**
- "选择通道4"
- "打开ch1和ch3"
- "勾选所有通道"
- "选择通道1、3、5并确定"
- "取消选择通道2"
- "全选并确认"

---

## 🚀 快速开始

### 1. 安装依赖

```powershell
# 安装 Python 依赖
pip install pyautogui pygetwindow
```

### 2. 确保 Ollama 运行

```powershell
# 检查 Ollama 是否运行
ollama list

# 如果没有运行，启动 Ollama
ollama serve
```

### 3. 运行 AI 控制器

```powershell
cd g:\qtlearning\aichanselect
python ai_controller.py
```

---

## 🎯 使用方法

### 方式一：直接运行 AI 控制器（推荐）

```powershell
python ai_controller.py
```

然后输入自然语言命令：
```
请输入命令: 选择通道4
请输入命令: 打开ch1、ch3和ch5
请输入命令: 全选并确定
请输入命令: 取消选择通道2
```

### 方式二：使用 OpenClaw 集成

#### 步骤 1: 复制 Skill 到 OpenClaw 目录

将 `openclaw_skill` 文件夹复制到你的 OpenClaw skills 目录：

```powershell
# OpenClaw skills 目录通常在：
# Windows: %USERPROFILE%\.openclaw\skills\
# 或: C:\Users\<用户名>\.openclaw\skills\

# 复制 skill
xcopy /E /I openclaw_skill %USERPROFILE%\.openclaw\skills\qt-channel-controller
```

#### 步骤 2: 在 OpenClaw 中使用

启动 OpenClaw WebUI 或 CLI，然后输入：
```
选择 Qt 通道4
```

或

```
打开 Qt 应用并选择通道1、3、5
```

---

## 🔧 高级配置

### 修改通道位置

如果你的 Qt 窗口大小不同，需要调整位置坐标：

编辑 `ai_controller.py` 中的 `CHANNEL_POSITIONS`：

```python
CHANNEL_POSITIONS = {
    1: (140, 200),   # 根据实际位置调整
    2: (190, 200),
    # ...
}
```

### 修改 Qt 应用路径

编辑 `ai_controller.py` 中的：

```python
QT_APP_PATH = r"你的应用路径.exe"
```

### 更换 Ollama 模型

编辑 `ai_controller.py` 中的模型名称：

```python
ollama_client = OllamaClient(model="DeepSeek-R1-7B:latest")
```

---

## 📝 命令语法

| 命令 | 说明 |
|------|------|
| `选择通道4` | 勾选通道4 |
| `打开ch1和ch3` | 勾选通道1和3 |
| `勾选所有通道` | 勾选全部8个通道 |
| `选择通道1、3、5并确定` | 选择后自动点击确定 |
| `取消选择通道2` | 取消勾选通道2 |
| `全选并确认` | 选择所有通道并确定 |
| `关闭通道4` | 取消勾选通道4 |

---

## 🐛 故障排除

### 问题 1: 找不到 Qt 窗口

**解决方案：**
1. 确保 Qt 应用已编译：`build\unknown-Debug\aichanselect.exe` 存在
2. 手动启动应用后再运行控制器
3. 检查窗口标题是否正确

### 问题 2: 点击位置不正确

**解决方案：**
1. 获取 Qt 窗口的实际坐标
2. 更新 `CHANNEL_POSITIONS` 中的坐标值

### 问题 3: Ollama 连接失败

**解决方案：**
```powershell
# 检查 Ollama 状态
ollama list

# 重启 Ollama
ollama serve

# 或使用简单模式（不使用 AI）
# 修改 ai_controller.py 中的 use_ollama = False
```

### 问题 4: 权限问题

**解决方案：**
以管理员身份运行 PowerShell 或 CMD

---

## 🔗 与 OpenClaw 深度集成

如果你想让 OpenClaw 完全控制这个 Qt 应用，可以创建一个更完整的 Skill：

### 创建 OpenClaw Skill 目录结构

```
%USERPROFILE%\.openclaw\skills\qt-aichan-controller\
├── SKILL.md
├── control_qt.py
└── __init__.py
```

### SKILL.md 内容

```markdown
---
openclaw:
  emoji: "🔘"
  requires:
    bins: ["python3"]
---

# Qt 通道选择控制器

## 描述
控制 AIChanSelect Qt 应用的通道选择功能

## 使用场景
- 自动化测试通道选择
- 通过语音/文本命令控制硬件通道

## 触发条件
当用户提到"通道"、"channel"、"ch"等关键词时

## 示例
- "选择通道4"
- "打开ch1和ch3"
- "全选并确定"
```

---

## 💡 扩展建议

1. **添加语音控制**：集成 SpeechRecognition 库
2. **添加 GUI 界面**：使用 tkinter 创建控制面板
3. **添加宏功能**：支持保存和回放操作序列
4. **网络控制**：通过 HTTP API 远程控制

---

## 📚 相关文件

- `ai_controller.py` - 主控制器程序
- `openclaw_skill/SKILL.md` - OpenClaw Skill 定义
- `openclaw_skill/control_qt.py` - OpenClaw Skill 实现
