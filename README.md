# TermRecorder - 终端调试会话录制与结构化存储

> **Install note (2026-12-03):** this project is not yet published to npm/PyPI. Install directly from GitHub until the first registry release.

## 项目名称
**TermRecorder**

## GitHub Repository Description
Record terminal debugging sessions as structured, searchable JSON. Transform ephemeral debugging into shareable, reproducible knowledge. Perfect for onboarding, debugging, and knowledge transfer.

## 项目描述
TermRecorder 将终端调试会话录制为结构化的 JSON 格式，支持检索、跳转和复现。它将临时的调试会话转化为可分享的知识资产，解决开发者日常的以下痛点：

- **调试过程无法保存**：调试会话结束即消失
- **复现困难**：同事无法复现你的调试步骤
- **知识沉淀**：没有系统化的调试知识库
- **新人培训成本高**：经验知识难以传递

## 核心功能

### 1. 会话录制 🎥
- 实时录制终端输入/输出
- 捕获命令、输出、错误码
- 记录时间戳和上下文

### 2. 结构化存储 📊
- 将会话转换为结构化 JSON
- 支持检索和分析
- 可视化会话流

### 3. 复现功能 🔁
- 一键复现调试会话
- 模拟环境变量
- 执行历史命令

### 4. 知识库 📚
- 按标签分类调试知识
- 搜索相似问题
- 生成调试报告

## 技术架构

```
termrecorder/
├── src/
│   ├── recorder.py      # 录制引擎
│   ├── parser.py        # 输出解析
│   ├── analyzer.py      # 分析引擎
│   ├── reporter.py      # 报告生成
│   └── cli.py          # 命令行界面
├── termrecorder.json    # 配置
└── README.md
```

## 使用示例

### 录制会话
```bash
# 启动录制
termrecorder record --session "debug-login-issue" --tag "auth" "auth/debug.py"

# 停止录制
termrecorder stop
```

### 查看会话
```bash
# 列表会话
termrecorder list --tag auth

# 查看会话细节
termrecorder view --session debug-login-issue
```

### 复现会话
```bash
# 复现会话
termrecorder replay --session debug-login-issue
```

## 安装方法

```bash
pip install "git+https://github.com/zkzWilliamzhou/termrecorder.git"
# 或
git clone https://github.com/yourname/termrecorder.git
cd termrecorder
pip install -e .
```

## 设计原则

1. **零配置**：开箱即用，无需复杂设置
2. **轻量级**：最小化资源消耗
3. **可搜索**：结构化存储便于检索
4. **可复现**：完整复现调试流程
5. **隐私安全**：本地存储，数据不外泄

## License
MIT License - 完全开源，允许商业使用修改和分发

## 为什么值得 10K+ Star

1. **首创性**：首个专注终端调试会话结构化存储的工具
2. **痛点解决**：解决调试知识沉淀的核心问题
3. **开发者需求**：新人培训、问题复现、知识积累
4. **AI 友好**：结构化数据可用于 AI 训练和分析