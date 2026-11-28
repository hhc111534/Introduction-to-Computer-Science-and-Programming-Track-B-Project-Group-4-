# Paper Reader 原型（独立桌面版）

这是「论文划词解释」的独立可运行原型，单独放在 `prototype/` 目录，不修改主仓库的 Flask 骨架（`app.py`、`paperlens/`、`docs/` 等保持不变）。

## 功能

上传 PDF → 划选正文中的术语 → 右侧给出结构化解释，并附上可点击跳转的原文证据。

- 术语解释区分「本文含义」与「通用背景」，证据不足时明确说明；
- 模型只能引用程序提供的 `evidence_id`，避免编造页码和出处；
- 支持离线 mock 模式，不配置 API Key 也能查看界面和检索效果。

## 运行

```bash
cd prototype
pip install pywebview
python desktop.py
```

Windows 也可以直接双击：

- `启动.bat`：真实模式（需要 DeepSeek API Key）
- `启动-离线演示.bat`：离线模式

只在浏览器里运行：

```bash
python server.py --mock
# 打开 http://127.0.0.1:8765/?pdf=demo.pdf
```

## 目录

```text
desktop.py            pywebview 桌面入口
server.py             本地 HTTP 服务（静态资源 + /api/explain + /api/settings）
key_store.py          API Key 存储（Windows DPAPI 加密）
paper_term_explainer/ 术语解释引擎（检索、Prompt、引用校验、CLI）
static/               页面、组件、示例 PDF、PDF.js
tests/                引擎单元测试
data/                 示例输入 JSON
```

## API Key

首次使用点页面右上角「设置」填入 `sk-...`。密钥用 Windows DPAPI 加密后保存在
`%APPDATA%\paper-reader\settings.json`，只有当前 Windows 用户能解密，不会写入仓库。
也可以通过环境变量 `DEEPSEEK_API_KEY` 提供，环境变量优先。

## 测试

```bash
python -m unittest discover -s tests
python -m paper_term_explainer examples/sample_input.json --dry-run
```

## 与主仓库的关系

主仓库的 `paperlens/` 是课程要求的模块化结构（Flask Web 应用）；本原型用于验证
「PDF 划词 + 上下文解释 + 引用溯源」这条链路，后续可以把其中的检索与解释逻辑
迁移到 `paperlens/terms/`、`paperlens/ai/`，页面部分迁移到 `paperlens/web/`。
