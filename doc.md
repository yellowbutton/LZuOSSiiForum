# 项目运行说明

## 项目简介

这是一个基于 Django 和 React 的博客系统，包含以下功能：

- 用户管理（注册、登录、个人信息管理）
- 博客文章管理（发布、编辑、删除、分类、标签）
- 评论系统（支持多级回复、点赞）
- 通知系统（文章被赞同、评论收到回复等）
- 搜索功能
- 审核系统

## 环境搭建

### 1. 后端环境

1. **安装 Python 3.10+**
2. **创建虚拟环境**
   ```bash
   python -m venv venv
   ```
3. **激活虚拟环境**
   - Windows: `venv\Scripts\activate`
   - Linux/Mac: `source venv/bin/activate`
4. **安装依赖**
   ```bash
   pip install -r requirements.txt
   ```
5. **数据库迁移**
   ```bash
   python manage.py migrate
   ```
6. **创建超级用户**
   ```bash
   python manage.py createsuperuser
   ```

### 2. 前端环境

前端会单独分发，您需要：

1. **安装 Node.js 16+**
2. **进入 frontend 目录**
   ```bash
   cd frontend
   ```
3. **安装依赖**
   ```bash
   npm install
   ```
4. **构建前端**
   ```bash
   npm run build
   ```

## 运行项目

### 1. 启动后端服务器和审核器

```bash
python manage.py runserver
```

```bash
python check.py
```

默认运行在 http://127.0.0.1:8000

### 2. 访问项目前端页面：http://127.0.0.1:8000

- 管理后台：http://127.0.0.1:8000/admin

## 处理 gitignore 中忽略的文件

### 1. llmapi 目录

如果需要使用 LLM 审核功能，您需要创建 `llmapi/apikey.py` 文件，内容如下：

```python
apis={
    "deepseek-chat": {
        "api_url": "https://api.deepseek.com/chat/completions",
        "api_key": "您的 deepseek API 密钥",
        "api_model": "deepseek-chat",
        "proxy_url": "-1"
    },
    "free":{
        "api_url": "https://open.bigmodel.cn/api/paas/v4/chat/completions",
        "api_key": "您的 glm API 密钥",
        "api_model": "glm-4.7-flash",
        "proxy_url": "-1"
    }
}
```

### 2. checkconfig.py 文件

如果需要使用自动审核脚本，您需要创建 `checkconfig.py` 文件，内容如下：

```python
adminname="admin"  # 管理员用户名
adminpassword="admin"  # 管理员密码
apiurl="http://127.0.0.1:8000"  # 后端 API 地址
```

### 3. 数据库文件

首次运行时，Django 会自动创建 `db.sqlite3` 数据库文件。

## 项目结构

- `blog/` - 博客核心功能
- `users/` - 用户管理
- `notifications/` - 通知系统
- `llmapi/` - LLM 相关功能（需自行创建）
- `config/` - 项目配置
- `frontend/` - 前端代码

## 注意事项

1. 本项目使用 SQLite 数据库，适用于开发和测试环境
2. 生产环境请使用更稳定的数据库（如 PostgreSQL）
3. 生产环境请修改 `config/settings.py` 中的 `SECRET_KEY`
4. 生产环境请设置 `DEBUG = False` 并配置 `ALLOWED_HOSTS`
