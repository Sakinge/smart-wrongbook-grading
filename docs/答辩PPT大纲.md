# AI 智能错题批改与学习诊断系统 — 答辩 PPT 大纲

> 总代码量：5,312 行 | 26 个源文件 | 6 张数据库表 | 14 个 API 端点 | 5 个前端页面

---

## 第一部分：项目概述（2-3 页）

### P1. 封面
- 题目：**AI 智能错题批改与学习诊断系统**
- 副标题：基于 Flask + DeepSeek 大模型的智能学习辅助平台
- 你的姓名 / 日期

### P2. 项目背景与痛点
- **传统批改的痛点**：
  - 老师手动批改作业耗时长、工作量大
  - 学生做完题不知道对错，缺乏即时反馈
  - 错题分散在试卷上，难以系统整理和复习
  - 学生不了解自己的知识薄弱点，盲目刷题
- **AI 如何解决**：
  - 上传作业文档 → AI 自动批改 → 错题自动入库 → 智能诊断薄弱点
  - 实现 "练习 → 批改 → 错题归纳 → 学习反馈" 的闭环

### P3. 系统目标
- 自动批改学生答案（判断对错 + 评分 + 解析）
- 自动构建错题本（分类、打标签、复习建议）
- 分析知识薄弱点（按学科/知识点统计）
- 提供个性化 AI 学习建议

---

## 第二部分：部署与开发流程（3-4 页）

### P4. 技术栈与部署
| 层级 | 技术 | 理由 |
|------|------|------|
| 后端 | Flask + Python | 轻量灵活 |
| 数据库 | SQLite + SQLAlchemy | 零配置，单文件部署 |
| AI | DeepSeek API (Chat) | 国产大模型，性价比高 |
| 前端 | HTML/CSS/JS + Jinja2 | 无构建工具，原生渲染 |
| 图表 | Chart.js | CDN 轻量引入 |
| 文档解析 | pdfplumber / python-docx | 纯 Python 提取 PDF/Word |

```bash
# 部署只需三步
pip install -r requirements.txt   # 安装依赖
编辑 .env 填入 DEEPSEEK_API_KEY    # 配置 AI
python app.py                     # 启动 → 访问 127.0.0.1:5000
```

### P7. 项目工程概况
- 代码总量：**5,312 行**，**26 个源文件**
- 数据库表：**6 张**（user / question / answer_record / wrong_question / upload_session / user_settings）
- API 端点：**14 个**，RESTful 风格
- 前端页面：**5 个功能页** + 独立登录页
- 测试覆盖：**47 项** E2E 测试全部通过
- 开发工具链：Claude Code + Superpowers 工作流 + frontend-design 技能

---

## 第三部分：系统架构设计（3-4 页）

### P8. 整体架构图
```
┌─────────────────────────────────────────┐
│              前端 (5 页面)               │
│  登录 → 工作台 → 批改中心 → 错题本 →    │
│  学习分析 → 设置                        │
│  侧边栏导航 + 独立登录页                │
└──────────────┬──────────────────────────┘
               │ RESTful JSON API
┌──────────────▼──────────────────────────┐
│           Flask 后端 (6 蓝图)            │
│  auth │ upload │ grading │ wrongbook   │
│  analysis │ settings                   │
│          ↕                              │
│  services/                              │
│  ai_service │ file_service │ analysis   │
└──────────────┬──────────────────────────┘
               │
┌──────────────▼──────────┐  ┌───────────┐
│   SQLite (6 张表)       │  │ DeepSeek  │
│   user / question /     │  │ API (Chat) │
│   answer_record /       │  │            │
│   wrong_question /      │  │            │
│   upload_session /      │  │            │
│   user_settings         │  │            │
└─────────────────────────┘  └───────────┘
```

### P9. 数据库设计
| 表名 | 核心字段 | 职责 |
|------|----------|------|
| **user** | username, password_hash | 用户认证 |
| **upload_session** | user_id, status, file_count | 追踪每次上传批次 |
| **question** | session_id, title, student_answer, correct_answer, subject, knowledge_point | 存储提取的题目 |
| **answer_record** | user_id, question_id, score, is_correct, ai_feedback | 批改记录 |
| **wrong_question** | user_id, question_id, error_reason, ai_tags, review_suggestion, mastery_status | 错题本 |
| **user_settings** | user_id, api_key_encrypted | 个人配置 |

### P10. API 路由设计
| 蓝图 | 端点 | 方法 | 功能 |
|------|------|------|------|
| **auth** | /api/auth/register | POST | 注册 |
| | /api/auth/login | POST | 登录 |
| | /api/auth/me | GET | 当前用户 |
| **upload** | /api/upload/files | POST | 上传文件 |
| | /api/upload/extract | POST | AI 提取题目 |
| | /api/upload/question | PUT/DELETE/POST | 编辑题目 |
| **grading** | /api/grading/one-shot | POST | 一键批改 |
| | /api/grading/result/<id> | GET | 查看结果 |
| **wrongbook** | /api/wrongbook/list | GET | 错题列表 |
| | /api/wrongbook/<id> | GET | 错题详情 |
| | /api/wrongbook/<id>/master | PUT | 标记已掌握 |
| | /api/wrongbook/add | POST | 手动录入 |
| | /api/wrongbook/search | GET | 搜索 |
| **analysis** | /api/analysis/overview | GET | 学习概览 |
| | /api/analysis/knowledge | GET | 知识点分布 |
| | /api/analysis/subjects | GET | 各科正确率 |
| | /api/analysis/suggestion | GET | AI 学习建议 |
| **settings** | /api/settings | GET/PUT | 配置管理 |
| | /api/settings/export | GET | 数据导出 |

### P11. AI 调用设计
- **题目结构化 Prompt**：从作业文档中提取题目编号、内容、学生答案、标准答案
- **批改评分 Prompt**：逐题判断对错、评分(0-100)、错误原因分析、知识点标注
- **错题分析 Prompt**：深入诊断错误本质、打标签、给出复习建议
- **学习诊断 Prompt**：根据统计数据生成个性化学习建议和薄弱点列表
- **调优策略**：temperature=0.3 保证输出稳定；JSON 格式约束防止乱输出；max_tokens 控制成本

---

## 第四部分：核心功能演示（5-6 页）

### P12. 功能1 — 用户认证
- 注册（用户名 3-20 字符 / 密码 6 位以上）
- 登录（错误提示 / 记住会话）
- 独立登录页设计（渐变背景 + 居中卡片）
- **演示**：注册 → 登录 → 进入工作台

### P13. 功能2 — 一键批改（核心）
- **流程**：选择学科 → 上传 PDF/Word → 点击"开始批改" → AI 处理 → 出结果
- **AI 处理链路**：
  1. pdfplumber/python-docx 提取文档文本
  2. 文本送入 DeepSeek Chat API，一次性完成题目识别 + 批改评分
  3. 正确题目记录分数，错误题目自动进入错题本
- **结果展示**：总题数 / 正确率 / 正确数 / 错误数 + 每题详情卡片（对错标记、答案对比、解析、知识点标签）
- **智能去重**：重复批改同一文档不重复录入错题
- **演示**：上传测试文档 → 一键批改 → 结果展示

### P14. 功能3 — 错题本
- **双入口**：
  - 批改后自动入库（错题自动收录）
  - 错题收录页面手动录入/上传文档
- **功能**：
  - 学科标签筛选 + 关键词搜索 + 掌握状态筛选
  - 点击展开详情抽屉：题目 / 学生答案 vs 正确答案（红绿对比）/ AI 错误分析 / 复习建议 / 知识点标签
  - 标记"已掌握"按钮
- **去重机制**：相同标题的错题不会重复录入
- **演示**：查看错题本 → 展开一道错题 → 查看 AI 分析 → 标记已掌握

### P15. 功能4 — 学习分析
- **4 个统计卡片**：总批改题数、整体正确率、错题总数、待掌握错题
- **各科正确率对比**（柱状图）：按学科维度展示正确率差异
- **知识点薄弱分布 Top 10**（横向柱状图）：哪些知识点错得最多
- **AI 学习诊断面板**：综合建议文字 + 薄弱点标签（可刷新重新生成）
- **演示**：打开学习分析 → 查看图表 → 阅读 AI 建议

### P16. 功能5 — 工作台与辅助功能
- **工作台 Dashboard**：
  - 3 个快捷入口：上传批改 / 错题本 / 学习报告
  - 统计概览 + 最近批改记录 + **每日学习名言**（孔子/爱因斯坦等 10 条随机）
- **设置页面**：
  - API Key 配置（密码框）
  - 个人信息修改
  - 数据导出 / 清除（需二次确认）
- **侧边栏导航**：5 个页面一键切换，用户头像 + 下拉菜单

---

## 第五部分：技术亮点（2-3 页）

### P17. 亮点1 — 智能去重机制
- 批改同一份文档多次不会重复录入错题
- 手动录入相同题目的错题会被拦截并提示
- 实现方式：按题目前 120 字符做前缀模糊匹配

### P18. 亮点2 — 人性化交互设计
- 独立登录页（不与主界面侧边栏耦合）
- 空状态引导（无错题时显示 🎉 + 去批改按钮，无数据时显示提示文案）
- Toast 消息提示（成功/失败即时反馈）
- 危险操作二次确认（清除数据需确认）
- 按钮 Loading 状态防重复提交
- 每日学习名言替代冷冰冰的 AI 建议（10 条轮换）

### P19. 亮点3 — 容错与健壮性
- AI 返回精度自动归一化（"75%" / 75 / 0.75 均正确处理）
- PDF/Word 文本提取失败时给出明确错误提示
- 非支持文件格式上传被前端+后端双重拦截
- API Key 优先级：用户设置 > 环境变量 > .env，避免误设假 Key 导致全线崩溃
- 47 项自动化 E2E 测试覆盖全部 API 和页面

---

## 第六部分：总结与展望（2 页）

### P20. 项目总结
| 维度 | 成果 |
|------|------|
| 代码量 | 5,312 行，26 个源文件 |
| 数据库 | 6 张表，SQLite 零配置 |
| API | 14 个端点，RESTful 风格 |
| 页面 | 5 个功能页面 + 独立登录页 |
| AI 能力 | 4 类 Prompt（识别/批改/分析/诊断） |
| 测试 | 47 项 E2E 测试全部通过 |
| 文档 | 设计文档 + 实现计划 + 答辩大纲 |

### P21. 未来展望
- **OCR 图片识别**：等 DeepSeek 支持 Vision API 后接入，实现拍照批改
- **多人协作**：教师端创建班级、批量批改
- **更多学科支持**：扩展到物理实验、英语作文等
- **移动端适配**：PWA 或小程序版本
- **数据看板增强**：学习曲线、用时统计、与同学对比

### P22. 致谢 / Q&A
- 感谢聆听，欢迎提问
- 现场演示系统

---

## 附录：演示准备清单

- [ ] 确保 `.env` 中配置了有效的 DeepSeek API Key
- [ ] 准备一份测试用 Word 文档（如 `题目测试.docx`）
- [ ] 提前启动 `python app.py`，确认服务正常
- [ ] 浏览器打开 `http://127.0.0.1:5000/login`
- [ ] 演示路径建议：
  1. 注册 → 登录 → 工作台
  2. 批改中心 → 上传文档 → 一键批改 → 看结果
  3. 错题本 → 展开详情 → 标记掌握
  4. 学习分析 → 看图表 → AI 建议
  5. 设置 → 配置 API Key
  6. 总结亮点
