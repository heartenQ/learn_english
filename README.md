# 📚 英语学习助手

基于**艾宾浩斯遗忘曲线（SM-2 算法）**的智能英语学习系统。支持多用户、自动筛选每日学习/复习内容、闪卡记忆、阅读理解。

## 快速开始

```bash
# 安装依赖
pip install -r requirements.txt

# 启动服务
python -m uvicorn main:app --host 127.0.0.1 --port 8000

# 浏览器打开 http://127.0.0.1:8000
```

或双击 `start.bat` 一键启动。

## 功能

| 模块 | 说明 |
|------|------|
| **智能复习** | SM-2 间隔重复算法，1/2/4/7/15/30 天间隔，Again/Hard/Good/Easy 四级评估 |
| **每日自动筛选** | 复习优先，系统根据待复习量自动调整新词数量（3~30 词/天） |
| **闪卡学习** | 点击翻转查看释义，键盘/点击评分，支持新词学习和旧词复习 |
| **词库浏览** | 搜索、等级筛选、分页，查看每个单词的学习状态和 SM-2 参数 |
| **阅读理解** | 5 篇预置文章 + 用户可添加，词库单词自动高亮，点击查看释义 |
| **理解测验** | 文章配套选择题，自动判分并记录成绩 |
| **多用户** | 输入用户名即可切换，学习进度完全隔离 |

## 技术栈

- **后端**: Python FastAPI + SQLite
- **前端**: 原生 HTML/CSS/JS（零构建步骤）
- **部署**: Windows 本地，单命令启动

## 项目结构

```
learn_english/
├── main.py                  # FastAPI 入口
├── app/
│   ├── database.py          # 数据库 DDL（10 张表）
│   ├── sm2.py               # SM-2 间隔重复算法
│   ├── seed.py              # 词库/文章/题目种子数据
│   ├── schemas.py           # Pydantic 模型
│   ├── router_users.py      # 用户 API
│   ├── router_words.py      # 单词/复习 API
│   ├── router_dashboard.py  # Dashboard API
│   └── router_articles.py   # 阅读 API
├── data/
│   └── words.json           # 6961 词（CET4/CET6/考研）
├── static/
│   ├── index.html           # SPA 外壳
│   ├── css/app.css          # 全局样式
│   └── js/                  # 前端模块（7 个 JS 文件）
├── build_wordbank.py        # 词库构建脚本
├── start.bat                # Windows 启动脚本
└── requirements.txt
```

## API 文档

启动后访问 `http://127.0.0.1:8000/docs` 查看 Swagger 文档。

## 词库

预置 **6,961 个单词**，覆盖：

- **CET4** — 4,531 词（大学英语四级）
- **CET6** — 1,149 词（大学英语六级，已去重）
- **POSTGRAD** — 1,281 词（考研/托福水平，已去重）

词库来源：[mahavivo/english-wordlists](https://github.com/mahavivo/english-wordlists) 开源项目。

如需重新构建词库：

```bash
python build_wordbank.py
```

## SM-2 算法说明

| 评分 | 含义 | 效果 |
|------|------|------|
| Again (1) | 完全遗忘 | 间隔重置为 1 天，EF -0.20 |
| Hard (2) | 回忆困难 | 间隔重置为 1 天，EF -0.14 |
| Good (3) | 正常回忆 | 进入下一间隔，EF +0.02 |
| Easy (4) | 轻松回忆 | 加速进入更长间隔，EF +0.10 |

间隔增长：1 → 6 → round(interval × EF) → ...，最大 365 天。间隔超过 21 天标记为"已掌握"。
