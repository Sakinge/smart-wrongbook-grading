# AI 智能错题批改与学情分析平台

> 上传一份 PDF / Word 作业，系统自动提取题目、逐题批改评分、归集错题本，并生成学情分析报告。
> 一个用 **Flask + DeepSeek 大模型 API** 实现的完整 Web 应用：6 个功能模块、14 张页面/接口、端到端测试覆盖。

![一键批改：20 道题全部逐题判分，自动统计正确率并归集错题](docs/screenshots/e3.png)

---

## 功能特性

| 模块 | 说明 |
|---|---|
| 🔐 用户认证 | 注册 / 登录 / 登出，密码哈希存储，Flask-Login 会话管理 |
| 📤 作业上传 | 支持 PDF / DOCX，`pdfplumber` / `python-docx` 提取文本，AI 自动结构化题目 |
| ✅ 一键批改 | 上传即批改：AI 逐题判分、给出错误原因、关联知识点、统计正确率与得分率 |
| 📕 错题本 | 自动归集 + 手动添加；按学科 / 知识点 / 掌握状态筛选；标记"已掌握" |
| 📊 学习分析 | 统计概览、知识点分布、学科正确率、AI 生成个性化学习建议（Chart.js 可视化） |
| ⚙️ 系统设置 | API Key 管理（优先级：环境变量 > 用户设置）、修改密码、数据导出与清空 |

### AI 调用设计（4 层提示词）

| 层 | 函数 | 输入 → 输出 |
|---|---|---|
| 1. 题目结构化 | `extract_questions_from_text()` | 作业文本 → `{questions:[{题号, 题干, 学生答案, 参考答案}]}` |
| 2. 批改评分 | `grade_answer()` | 单题 → `{score, is_correct, feedback, error_reason, knowledge_point}` |
| 3. 错题诊断 | `analyze_wrong()` | 错题 → `{ai_tags, error_reason, review_suggestion}` |
| 4. 学情画像 | `generate_suggestion()` | 全量统计 → `{suggestion_text, weak_points[]}` |

- 统一 `temperature=0.3` 降低随机性，保证判分标准一致；
- 全部要求模型返回 **JSON**，由 `_extract_json()` 做容错解析（兼容 markdown 代码块包裹）；
- `max_tokens` 按任务类型动态设置，控制调用成本。

---

## 实际效果

**批改结果逐题可见**：每题给出「正确/错误」判定、学生答案与正确答案对照、得分，以及 AI 给出的判断依据。

| 错题详情：错误原因分析、复习建议、知识点标签、AI 评语 | 学习分析：知识点薄弱分布 Top 10 + AI 学情诊断 |
|---|---|
| ![](docs/screenshots/e5.png) | ![](docs/screenshots/e6.png) |

**错题本自动归集，也支持手动补录**：

| 手动录入错题（AI 反向分析错因） | 登录与用户体系 |
|---|---|
| ![](docs/screenshots/e4.png) | ![](docs/screenshots/e2.png) |

---

## 技术栈

- **后端**：Python 3.10+ / Flask 3.1 / Flask-SQLAlchemy / Flask-Login
- **数据库**：SQLite（零配置，自动建表）
- **大模型**：DeepSeek Chat API（OpenAI SDK 兼容接口）
- **文档解析**：pdfplumber / python-docx
- **前端**：原生 HTML/CSS/JS + Jinja2 模板 + Chart.js

## 项目结构

```
zuoyepigai/
├── app.py                  # 应用工厂：蓝图注册、登录管理、页面路由
├── config.py               # 配置：数据库、上传目录、API Key、模型名
├── models.py               # 6 张数据表：User / UserSettings / UploadSession /
│                           #            Question / AnswerRecord / WrongQuestion
├── routes/                 # 6 个业务蓝图
│   ├── auth.py             #   注册/登录/登出/当前用户
│   ├── upload.py           #   文件上传、文本提取、题目增删改
│   ├── grading.py          #   一键批改、批改结果查询
│   ├── wrongbook.py        #   错题列表/搜索/详情/标记掌握/手动添加
│   ├── analysis.py         #   统计概览/知识点/学科/学情建议
│   └── settings.py         #   API Key、个人资料、数据导出/清空
├── services/               # 3 层服务
│   ├── ai_service.py       #   4 层提示词 + JSON 解析 + API Key 管理
│   ├── analysis_service.py #   统计聚合计算
│   └── file_service.py     #   PDF/DOCX 文本提取
├── static/                 # style.css / api.js / charts.js / upload.js
├── templates/              # 7 个 Jinja2 页面
├── tests/final_check.py    # 47 项端到端自动检查
└── docs/                   # 设计文档、答辩大纲、界面截图
```

## 快速开始

```bash
# 1. 安装依赖
python -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate
pip install -r requirements.txt

# 2. 配置 API Key
cp .env.example .env
# 编辑 .env，填入你的 DeepSeek API Key（https://platform.deepseek.com/）

# 3. 启动
python app.py
# 打开 http://127.0.0.1:5000
```

首次启动会自动创建 `instance/zuoyepigai.db` 并建好 6 张表，无需手动初始化。

## 运行测试

```bash
# 先启动服务，再开另一个终端执行
python tests/final_check.py
```

测试脚本共 47 项检查，覆盖：CSS 完整性、注册/登录/重复注册、5 个页面可达性、
4 个静态资源、一键批改全流程、批改去重、错题本增删改查、学情分析 4 个接口、
设置 4 个接口、登出、边界情况（空账号、非法 ID）。

## 项目数据

| 指标 | 数值 |
|---|---|
| 源码行数 | 约 5,300 行（Python 2,095 / 模板 1,301 / CSS+JS 2,068） |
| 源文件数 | 26 个（Python 15 + 模板 7 + 静态 4） |
| 数据表 | 6 张 |
| API 接口 | 25 个 RESTful 端点，分属 6 个蓝图 |
| 自动化检查 | 47 项端到端检查 |

## 说明与限制

- 本项目为**课程团队项目**（5 人，本人任组长，负责系统整体设计、AI 调用方案与答辩汇报）；
  代码在 Claude Code 辅助下完成，设计文档与实现计划见 `docs/specs/`。
- 大模型能力依赖 DeepSeek API，需自备 Key；未配置 Key 时批改类接口会返回明确错误。
- 目前仅支持 PDF / DOCX，**图片拍照批改（OCR）尚未实现**，属于后续规划。
- 本地单机部署，未做生产级优化（无 Nginx/Gunicorn、无多用户并发压测）。

## License

本项目仅用于学习与作品展示。第三方依赖遵循其各自许可证。

## 许可

[MIT License](LICENSE) —— 仓库中由我编写的代码与文档可自由使用，保留版权声明即可。

> 第三方内容（如 STM32 标准外设库、iTransformer 模型实现、上游数据集等）仍遵循其各自的许可证，详见上方的「来源与版权」说明。
