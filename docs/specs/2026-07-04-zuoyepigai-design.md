# AI智能错题批改与学习诊断系统 — 设计文档

> 日期：2026-07-04
> 状态：已确认

## 一、项目概述

面向学生的智能学习辅助平台，实现"练习 → 批改 → 错题归纳 → 学习反馈"闭环。

**技术栈**：Flask + SQLite + DeepSeek API + HTML/CSS/JS + Chart.js

## 二、系统架构

```
前端 (HTML/CSS/JS)              Flask 后端 (Python)            SQLite 数据库
┌──────────────────┐    ┌──────────────────────────┐    ┌──────────────┐
│ 登录 → 首页      │    │ /auth    用户认证模块      │    │ user         │
│  ├─ 批改页       │───▶│ /grading AI批改模块        │───▶│ question     │
│  ├─ 错题整理页   │    │ /wrongbook 错题本模块      │    │ answer_record│
│  ├─ 错题本页     │    │ /analysis 学习分析模块      │    │ wrong_question│
│  └─ 学习分析页   │    │          ↕                │    └──────────────┘
└──────────────────┘    │   DeepSeek API             │
                        └──────────────────────────┘
```

前后端分离，Flask提供RESTful JSON API，前端用原生fetch调用。

## 三、双模式设计

### 模式一：批改模式
题目 + 标准答案 + 学生答案 → AI判断对错、评分(0-100)、错误原因、标准解析 → 错题自动入库

### 模式二：错题整理模式
直接录入错题内容 → AI分析归类、打知识点标签 → 入库

两者可串联（批改后自动入错题本），也可独立使用。首页提供两个入口卡片。

## 四、数据库设计

### 表1：user 用户表
| 字段 | 类型 | 约束 | 说明 |
|------|------|------|------|
| id | INTEGER | PK, AUTOINCREMENT | 主键 |
| username | VARCHAR(50) | UNIQUE, NOT NULL | 用户名 |
| password_hash | VARCHAR(128) | NOT NULL | 密码哈希(werkzeug) |

### 表2：question 题目表
| 字段 | 类型 | 约束 | 说明 |
|------|------|------|------|
| id | INTEGER | PK, AUTOINCREMENT | 主键 |
| user_id | INTEGER | FK → user.id | 归属用户 |
| title | TEXT | NOT NULL | 题目内容 |
| subject | VARCHAR(50) | DEFAULT '通用' | 学科 |
| correct_answer | TEXT | NOT NULL | 标准答案 |
| knowledge_point | VARCHAR(200) | — | 知识点标签 |
| source | VARCHAR(20) | DEFAULT 'grading' | grading / manual |

### 表3：answer_record 答题记录
| 字段 | 类型 | 约束 | 说明 |
|------|------|------|------|
| id | INTEGER | PK, AUTOINCREMENT | 主键 |
| user_id | INTEGER | FK → user.id | 用户 |
| question_id | INTEGER | FK → question.id | 题目 |
| user_answer | TEXT | NOT NULL | 学生答案 |
| score | INTEGER | 0-100 | AI评分 |
| is_correct | BOOLEAN | — | 是否正确 |
| ai_feedback | TEXT | — | AI批改反馈全文 |
| created_time | DATETIME | DEFAULT NOW | 提交时间 |

### 表4：wrong_question 错题本
| 字段 | 类型 | 约束 | 说明 |
|------|------|------|------|
| id | INTEGER | PK, AUTOINCREMENT | 主键 |
| user_id | INTEGER | FK → user.id | 用户 |
| question_id | INTEGER | FK → question.id | 关联题目 |
| error_reason | TEXT | — | 错误原因 |
| ai_tags | VARCHAR(500) | — | AI归类的知识点标签 |
| review_status | VARCHAR(20) | DEFAULT '未复习' | 未复习/已复习 |
| created_time | DATETIME | DEFAULT NOW | 入库时间 |

## 五、API路由设计

所有接口返回JSON，前缀 `/api`。

### /auth — 用户认证
- `POST /api/auth/register` — 注册 {username, password}
- `POST /api/auth/login` — 登录 {username, password}，返回session
- `POST /api/auth/logout` — 登出

### /grading — AI批改
- `POST /api/grading/submit` — 提交批改请求
  - 入参：{subject, title, correct_answer, user_answer}
  - 出参：{question_id, score, is_correct, ai_feedback, error_reason, ai_tags, auto_saved: true}

### /wrongbook — 错题本
- `POST /api/wrongbook/add` — 手动录入错题
  - 入参：{subject, title, user_answer, correct_answer(可选), error_description}
  - 出参：{id, ai_tags, error_reason}
- `GET /api/wrongbook/list` — 错题列表
  - 参数：?subject=&status=&page=&per_page=
  - 出参：{items: [...], total, page, per_page}
- `GET /api/wrongbook/<id>` — 错题详情
- `PUT /api/wrongbook/<id>/review` — 标记已复习

### /analysis — 学习分析
- `GET /api/analysis/overview` — 总览统计
  - 出参：{total_questions, correct_rate, total_wrong, weekly_trend: [...]}
- `GET /api/analysis/knowledge` — 知识点错误分布
  - 出参：[{tag, count, rate}, ...]
- `GET /api/analysis/suggestion` — AI学习建议
  - 出参：{suggestion_text, weak_points: [...]}

## 六、前端页面

### 1. 登录页 `/`
- 居中登录卡片，渐变背景
- 表单：用户名 + 密码 → 登录/注册切换

### 2. 首页 `/home`
- 顶部导航栏（首页 | 错题本 | 学习分析 | 退出）
- 两个大入口卡片：
  - 📝 **开始批改** → `/grading`
  - 📋 **整理错题** → `/wrongbook/add`

### 3. 批改页 `/grading`
- 表单：学科下拉、题目内容、标准答案、学生答案
- 提交后显示AI批改结果卡片：分数、对错标记、解析、错误原因
- 自动将错题入库

### 4. 错题整理页 `/wrongbook/add`
- 表单：学科、题目、我的答案、标准答案(可选)、错误描述
- 提交 → AI分析打标签 → 展示结果

### 5. 错题本页 `/wrongbook`
- 筛选栏：学科、复习状态
- 错题列表卡片（题目摘要、知识点标签、状态标记）
- 点击展开AI解析详情
- 可标记已复习

### 6. 学习分析页 `/analysis`
- 顶部统计卡片行（总题数、正确率、错题数、待复习数）
- Chart.js 柱状图：知识点错误分布
- Chart.js 折线图：近期正确率趋势
- AI学习建议面板

## 七、AI Prompt设计

### 批改Prompt
```
你是一位专业的作业批改老师。请批改以下学生答案：
学科：{subject}
题目：{title}
标准答案：{correct_answer}
学生答案：{user_answer}

请返回JSON格式：
{"score": 0-100, "is_correct": true/false, "feedback": "详细批改评语", "error_reason": "错误原因(如正确则为空)", "knowledge_point": "涉及的知识点标签"}
```

### 错题整理Prompt
```
你是一位学习诊断专家。请分析以下错题：
学科：{subject}
题目：{title}
学生答案：{user_answer}
错误描述：{error_description}

请返回JSON格式：
{"ai_tags": "知识点标签(逗号分隔)", "error_reason": "错误原因分析", "review_suggestion": "复习建议"}
```

### 学习诊断Prompt
```
你是一位学习顾问。根据以下错题数据分析学生薄弱点：
{错题统计数据}

请返回JSON格式：
{"suggestion_text": "综合学习建议", "weak_points": ["薄弱点1", "薄弱点2", ...]}
```

## 八、项目文件结构

```
Zuoyepigai/
├── app.py                    # Flask应用入口
├── config.py                 # 配置(DB路径、API Key等)
├── models.py                 # SQLAlchemy/SQLite模型
├── routes/
│   ├── __init__.py
│   ├── auth.py               # 用户认证路由
│   ├── grading.py            # AI批改路由
│   ├── wrongbook.py          # 错题本路由
│   └── analysis.py           # 学习分析路由
├── services/
│   ├── __init__.py
│   ├── ai_service.py         # DeepSeek API调用封装
│   └── analysis_service.py   # 统计计算服务
├── static/
│   ├── css/
│   │   └── style.css
│   └── js/
│       ├── api.js            # 前端API调用封装
│       └── charts.js         # Chart.js图表初始化
├── templates/
│   ├── base.html             # 基础布局模板
│   ├── login.html
│   ├── home.html
│   ├── grading.html
│   ├── wrongbook_add.html
│   ├── wrongbook_list.html
│   └── analysis.html
├── docs/
│   └── superpowers/specs/
│       └── 2026-07-04-zuoyepigai-design.md
└── requirements.txt
```
