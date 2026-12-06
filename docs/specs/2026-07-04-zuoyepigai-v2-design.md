# AI智能错题批改与学习诊断系统 V2 — 设计文档

> 日期：2026-07-04
> 状态：已确认
> 继承：完全重写 V1，仅保留 Prompt 设计思路

## 一、项目概述

面向学生的智能学习辅助平台，**核心流程：上传作业文档 → AI提取题目 → 确认 → AI批改 → 错题入库 → 学习分析**。

**技术栈**：Flask + SQLite + DeepSeek API (Vision + Chat) + HTML/CSS/JS + Chart.js
**UI技能**：frontend-design 辅助前端设计
**设计参考**：作业帮等成熟产品

## 二、系统架构

```
前端 (SPA风格，侧边栏导航)
├── 工作台 Dashboard
├── 批改中心 (上传→提取→确认→批改→报告)
├── 错题本 (筛选/搜索/展开/导出)
├── 学习分析 (统计卡片+图表+AI建议)
└── 设置 (API Key/个人信息/数据管理)

Flask 后端
├── 文件上传解析模块 (图片/PDF/Word)
├── AI服务层
│   ├── Vision调用: OCR + 题目结构化提取
│   ├── Grading调用: 批改评分
│   ├── Analysis调用: 错题分析 + 学习诊断
│   └── Chat调用: 学习建议生成
├── 业务逻辑层
│   ├── auth.py      用户认证
│   ├── upload.py    文件上传+解析
│   ├── grading.py   批改管理
│   ├── wrongbook.py 错题本
│   └── analysis.py  统计分析
└── SQLite 数据库
    ├── user
    ├── upload_session (上传批次)
    ├── question (提取的题目)
    ├── answer_record (批改记录)
    ├── wrong_question (错题本)
    └── user_settings (用户设置)
```

## 三、核心流程

### 批改流程 (分步确认)
Step 1: 上传文件 → 拖拽/点击，支持 jpg/png/pdf/docx，多文件
Step 2: AI提取 → Vision识别题目、学生答案、标准答案 → 展示为可编辑卡片列表
Step 3: 确认批改 → 用户确认/调整题目 → AI逐题批改 → 实时展示
Step 4: 批改报告 → 总览统计 + 逐题详情 + 错题自动入库 + 可导出

### 错题整理流程
直接上传/手动录入错题 → AI分析原因+打标签 → 入库

## 四、页面设计

### 全局布局
- **左侧边栏**（240px固定）：Logo + 用户头像下拉(个人信息/退出) + 5个导航菜单(带图标)
- **右侧内容区**：面包屑 + 页面内容

### 页面1：工作台 Dashboard `/`
- 欢迎语 "你好，{用户名} 👋" + 日期
- 3个快捷操作入口卡片
- 4个统计数字卡片（总批改数/正确率/错题数/待复习）
- 最近批改记录列表
- 今日AI学习建议

### 页面2：批改中心 `/grading`
- 大拖拽上传区域 (支持多文件，显示格式提示)
- 已上传文件队列（缩略图/文件名/状态/删除按钮）
- "开始提取"按钮 → 加载动画+进度提示 → 题目卡片列表
- 每张题目卡片可编辑（学科下拉/题目内容/答案/标准答案）+ 可删除 + 可手动添加
- "开始批改"按钮 → 逐题评分动画 → 完整批改报告
- 导出PDF按钮

### 页面3：错题本 `/wrongbook`
- 顶部：学科Tab筛选 + 搜索框 + 状态筛选
- 错题卡片网格（卡片式布局，显示题目摘要/知识点标签/日期/状态徽章）
- 点击展开详情面板（原题/错误答案/正确答案/AI解析/复习建议）
- "标记已掌握"按钮（带动画效果）
- 导出错题PDF

### 页面4：学习分析 `/analysis`
- 4个统计卡片
- Chart.js 横向柱状图：知识点错误分布 Top10
- Chart.js 折线图：近30天正确率趋势
- AI学习建议面板（含薄弱点标签，可刷新）

### 页面5：设置 `/settings`
- DeepSeek API Key 配置（密码框，保存后生效）
- 个人信息（用户名/密码修改）
- 数据管理（导出全部数据/清除数据-需确认）

## 五、侧边栏登出设计
- 用户头像+用户名在侧边栏底部
- 点击弹出下拉菜单：个人设置 / 退出登录
- 退出前弹出确认对话框

## 六、数据库设计

### 新增：upload_session 上传批次表
| 字段 | 类型 | 说明 |
|------|------|------|
| id | INTEGER PK | 主键 |
| user_id | FK | 用户 |
| status | VARCHAR(20) | uploading/extracting/ready/grading/done |
| file_count | INTEGER | 文件数量 |
| created_time | DATETIME | 创建时间 |

### 新增：user_settings 用户设置表
| 字段 | 类型 | 说明 |
|------|------|------|
| id | INTEGER PK | 主键 |
| user_id | FK | 用户 |
| api_key_encrypted | TEXT | 加密存储的API Key |
| updated_time | DATETIME | 更新时间 |

### 保留并优化：user / question / answer_record / wrong_question
- question 新增 session_id FK 关联上传批次
- question 新增 question_number 题号
- wrong_question 新增 mastery_status 掌握状态

## 七、AI调用设计

### 调用1：Vision - 题目结构化提取
```
你是一个作业批改系统的OCR引擎。请分析这张作业图片，提取所有题目。
对每道题识别：题号、题目内容、学生的作答内容。
如果文档中包含标准答案或批改痕迹，也请识别出来。

返回JSON格式：
{"questions": [{"number": 1, "content": "...", "student_answer": "...", "reference_answer": "..."}]}
```

### 调用2：Chat - 批改评分 (保留V1的详细Prompt)
### 调用3：Chat - 错题分析 (保留V1的详细Prompt)  
### 调用4：Chat - 学习诊断 (保留V1的详细Prompt)

## 八、配置简化
- `.env` 仅需 `DEEPSEEK_API_KEY`（用户也可在设置页面填入）
- `SECRET_KEY` 自动生成随机字符串，不暴露给用户
- API Key 支持两种来源优先级：用户设置页 > 环境变量 > .env文件

## 九、项目文件结构（重写版）

```
Zuoyepigai/
├── app.py
├── config.py
├── models.py
├── requirements.txt
├── .env
├── routes/
│   ├── __init__.py
│   ├── auth.py
│   ├── upload.py          # 文件上传+解析
│   ├── grading.py
│   ├── wrongbook.py
│   ├── analysis.py
│   └── settings.py        # 用户设置
├── services/
│   ├── __init__.py
│   ├── ai_service.py      # DeepSeek Vision + Chat
│   ├── file_service.py    # 文件处理(PDF/Word解析)
│   └── analysis_service.py
├── static/
│   ├── css/
│   │   └── style.css
│   └── js/
│       ├── api.js
│       ├── charts.js
│       └── upload.js       # 文件上传交互
├── templates/
│   ├── base.html           # 侧边栏布局
│   ├── dashboard.html
│   ├── grading.html
│   ├── wrongbook.html
│   ├── analysis.html
│   └── settings.html
├── uploads/                # 上传文件临时目录
└── docs/superpowers/
    ├── specs/
    └── plans/
```

## 十、技术要点

1. **前端**：调用 `frontend-design` 技能生成专业UI，侧边栏布局
2. **文件处理**：图片直接 base64 送 DeepSeek Vision；PDF 用 pdfplumber 提取文本后送AI；Word 用 python-docx 提取文本后送AI
3. **交互**：上传进度动画、逐题批改动画、标记掌握动画、Toast消息提示
4. **API Key安全**：服务端存储，可加密，用户可在设置页配置自己的Key
5. **导出**：批改报告和错题本支持导出PDF（用浏览器打印或后端生成）
