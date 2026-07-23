# 历史剪贴板 (History C+V)
基于python运行在 Windows 11 上的轻量级剪贴板历史管理器。常驻系统托盘，持续记录你复制的文字和图片，支持搜索、置顶和快速回贴。
## 功能
- **文字 & 图片记录** — 自动捕获复制到剪贴板的文字和图片
- **卡片式历史** — 时间降序排列，置顶优先，一目了然
- **搜索过滤** — 输入关键词实时筛选历史记录
- **置顶 & 删除** — 重要内容置顶保护，不需要的可随时删除
- **点击回贴** — 点击卡片即可将内容写回剪贴板
- **存储时长** — 可选 1天 / 3天 / 5天 自动清理过期记录
- **全局热键** — Ctrl+Shift+V 快速呼出/隐藏窗口
- **系统托盘** — 后台常驻，不占任务栏空
## 安装
```bash
# 克隆后进入目录
cd "history c+v"
# 安装（自动处理依赖）
pip install -e .
```
安装完成后，系统中会出现两个命令：`clipboard-history` 和 `clipboard`。
## 运行
**方式一（推荐）：双击 `粘贴板.bat`** 一键启动
**方式二：命令行**
```bash
clipboard-history
# 或
clipboard
```
**方式三：直接运行源码**
```bash
python src/main.py
```
启动后会在系统托盘看到蓝色剪贴板图标，开始复制内容即可自动记录。按 `Ctrl+Shift+V` 快速呼出窗口。
## 技术栈
- Python 3.10+
- CustomTkinter — GUI 界面
- pystray — 系统托盘
- SQLite — 数据存储
- pywin32 — 剪贴板访问
- pynput — 全局热键
## 项目结构

```
├── src/
│   ├── main.py              # 应用入口
│   ├── config.py            # 配置管理
│   ├── database.py          # 数据库层
│   ├── clipboard_monitor.py # 剪贴板监听
│   ├── tray_app.py          # 系统托盘
│   └── gui/
│       ├── main_window.py   # 主窗口
│       ├── card_widget.py   # 历史卡片组件
│       ├── search_bar.py    # 搜索栏
│       └── settings_dialog.py # 设置对话框
├── docs/                    # 设计文档
├── assets/                  # 图标资源
└── requirements.txt
```
## 许可
MIT License
