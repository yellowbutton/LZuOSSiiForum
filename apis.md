# 前端接口文档（font.md）

本文档是前端开发唯一接口文档来源。
后续所有接口变更、字段变更、权限变更，都只在本文档维护。

## 1. 基础约定

- 基础前缀：`/api`
- 鉴权方式：`SessionAuthentication` + `BasicAuthentication`
- CSRF：所有写操作（POST/PATCH/PUT/DELETE）需带 CSRF token，详见 Django 官方文档。
- 登录态：推荐前端使用 Cookie 会话（登录接口返回会话）
- 数据格式：`application/json`
- 分页：
  - `page`：页码（从 1 开始）
  - `page_size`：每页条数（默认 10，最大 50）

### 1.1 通用错误返回

常见错误结构：

```json
{
  "detail": "错误说明"
}
```

参数校验错误常见结构：

```json
{
  "field_name": ["错误说明"]
}
```

---

### 1.2 文章状态说明

- `draft`：草稿，仅作者本人可见，可随时编辑。
- `reviewing`：审核中，普通用户发布/修改后自动进入，管理员可见并可审核。
- `cantpub`：不可发布，审核未通过，普通用户修改后会回到 reviewing。
- `published`：已发布，所有用户可见。

---

### 1.3 评论状态说明

- `pending`：待审核，普通用户创建/修改评论后自动进入，管理员可审核。
- `published`：已发布，所有用户可见。
- `rejected`：已驳回，审核未通过，仅作者和管理员可见。

---

## 2. 用户与登录模块

### 2.1 注册用户

- 路径：`POST /api/user`
- 权限逻辑：匿名可访问（`AllowAny`）
- 请求参数：
  - `username` string 必填
  - `email` string 选填（不校验邮箱格式，允许任意字符串）
  - `level` number 选填，用户等级（1~5，默认 1）
  - `password` string 必填
- 请求示例：

```json
{
  "username": "tom",
  "email": "tom@example.com",
  "password": "12345678"
}
```

- 成功返回（201）：

```json
{
  "id": 2,
  "username": "tom",
  "email": "tom@example.com",
  "level": 1
}
```

---

### 2.2 查询用户列表

- 路径：`GET /api/user`
- 权限逻辑：
  - 必须登录
  - 仅超级管理员可访问
- 查询参数：无
- 成功返回（200）：数组（当前接口未分页）

```json
[
  {
    "id": 1,
    "username": "admin",
    "email": "admin@example.com",
    "level": 1
  }
]
```

- 无权限返回（403）：

```json
{
  "detail": "只有超级管理员可以查询用户列表。"
}
```

---

### 2.3 查询用户详情

- 路径：`GET /api/user/{id}`
- 权限逻辑：
  - 必须登录
  - 超管可查任意用户
  - 普通用户仅能查询自己
- 路径参数：
  - `id` number 用户 ID
- 成功返回（200）：

```json
{
  "id": 2,
  "username": "tom",
  "email": "tom@example.com",
  "level": 1
}
```

---

### 2.4 更新用户（整体）

- 路径：`PUT /api/user/{id}`
- 权限逻辑：同 2.3
- 请求参数：
  - `username` string 选填
  - `email` string 选填（不校验邮箱格式，允许任意字符串）
  - `level` number 选填（1~5）
  - `password` string 选填（传入则更新密码哈希）
- 成功返回（200）：更新后的用户对象

---

### 2.5 更新用户（局部）

- 路径：`PATCH /api/user/{id}`
- 权限逻辑：同 2.3
- 请求参数：同 2.4（可只传部分字段）
- 成功返回（200）：更新后的用户对象

---

### 2.6 删除用户

- 路径：`DELETE /api/user/{id}`
- 权限逻辑：同 2.3
- 成功返回（204）：空响应体

---

### 2.7 登录

- 路径：`POST /api/login`
- 权限逻辑：匿名可访问（`AllowAny`）
- 请求参数：
  - `username` string 必填
  - `password` string 必填
- 请求示例：

```json
{
  "username": "tom",
  "password": "12345678"
}
```

- 成功返回（200）：

```json
{
  "detail": "登录成功。",
  "id": 2,
  "username": "tom"
}
```

- 失败返回（400）：

```json
{
  "detail": "用户名或密码错误。"
}
```

---

### 2.8 登录状态检查

- 路径：`GET /api/login`
- 权限逻辑：必须登录
- 成功返回（200）：

```json
{
  "authenticated": true,
  "id": 2,
  "username": "tom"
}
```

---

### 2.9 退出登录

- 路径：`DELETE /api/login`
- 权限逻辑：必须登录
- 成功返回（200）：

```json
{
  "detail": "已退出登录。"
}
```

---

## 3. 博客分类模块

### 3.1 分类列表

- 路径：`GET /api/blog/categories`
- 权限逻辑：公开可读
- 查询参数：无
- 成功返回（200）：

```json
[
  {
    "id": 1,
    "name": "后端",
    "slug": "backend",
    "created_at": "2026-03-26T10:00:00+08:00",
    "updated_at": "2026-03-26T10:00:00+08:00"
  }
]
```

---

### 3.2 分类详情

- 路径：`GET /api/blog/categories/{id}`
- 权限逻辑：公开可读
- 路径参数：`id` number
- 成功返回（200）：同 3.1 单对象

---

### 3.3 创建分类

- 路径：`POST /api/blog/categories`
- 权限逻辑：仅管理员可操作（`IsAdminUser`）
- 请求参数：
  - `name` string 必填
- 说明：`slug` 由后端根据 `name` 自动生成（唯一）
- 成功返回（201）：创建后的分类对象

---

### 3.4 更新分类

- 路径：`PUT /api/blog/categories/{id}`
- 权限逻辑：仅管理员可操作
- 请求参数：`name` string 必填
- 说明：`slug` 为只读字段，不支持手动修改
- 成功返回（200）：更新后的分类对象

---

### 3.5 局部更新分类

- 路径：`PATCH /api/blog/categories/{id}`
- 权限逻辑：仅管理员可操作
- 请求参数：`name` string 选填
- 说明：`slug` 为只读字段，不支持手动修改
- 成功返回（200）：更新后的分类对象

---

### 3.6 删除分类

- 路径：`DELETE /api/blog/categories/{id}`
- 权限逻辑：仅管理员可操作
- 成功返回（204）：空响应体

---

## 4. 博客标签模块

### 4.1 标签列表

- 路径：`GET /api/blog/tags`
- 权限逻辑：公开可读
- 成功返回（200）：数组

```json
[
  {
    "id": 1,
    "name": "Django",
    "slug": "django",
    "created_at": "2026-03-26T10:00:00+08:00",
    "updated_at": "2026-03-26T10:00:00+08:00"
  }
]
```

---

### 4.2 标签详情

- 路径：`GET /api/blog/tags/{id}`
- 权限逻辑：公开可读
- 成功返回（200）：单个标签对象

---

### 4.3 创建标签

- 路径：`POST /api/blog/tags`
- 权限逻辑：必须登录（`IsAuthenticatedOrReadOnly`）
- 请求参数：
  - `name` string 必填
- 说明：`slug` 由后端根据 `name` 自动生成（唯一）
- 成功返回（201）：创建后的标签对象

---

## 5. 文章模块

### 5.1 文章列表

- 路径：`GET /api/blog/posts`
- 权限逻辑：公开可读
- 查询参数：
  - `author` number 选填，按作者用户 ID 筛选
  - `category` number 选填，按分区 ID 筛选
  - `tag` number 选填，按标签 ID 筛选
  - `page` number 选填
  - `page_size` number 选填
  - `sort` string 选填，支持：
    - `latest_published`（默认）
    - `latest_interaction`
    - `most_liked`
    - `most_viewed`
    - `hot`
- 可见性逻辑：
  - 匿名：仅 `published`
  - 普通登录：`published` + 自己的文章（含 `draft/reviewing/cantpub`）
  - 超管：全部
- 成功返回（200，分页）：

```json
{
  "count": 100,
  "next": "http://127.0.0.1:8000/api/blog/posts?page=2",
  "previous": null,
  "results": [
    {
      "id": 1,
      "title": "第一篇",
      "slug": "first-post",
      "content": "正文",
      "status": "published",
      "author": {
        "id": 2,
        "username": "tom",
        "level": 1
      },
      "category": 1,
      "category_name": "后端",
      "tags_detail": [
        {
          "id": 1,
          "name": "Django",
          "slug": "django",
          "created_at": "2026-03-26T10:00:00+08:00",
          "updated_at": "2026-03-26T10:00:00+08:00"
        }
      ],
      "published_at": "2026-03-26T10:20:00+08:00",
      "view_count": 12,
      "agree_count": 4,
      "hot_score": 17.8,
      "last_interacted_at": "2026-03-26T10:30:00+08:00",
      "created_at": "2026-03-26T10:10:00+08:00",
      "updated_at": "2026-03-26T10:30:00+08:00"
    }
  ]
}
```

---

### 5.2 文章详情

- 路径：`GET /api/blog/posts/{id}`
- 权限逻辑：公开可读（但受可见性过滤）
- 额外行为：每次请求会自动 `view_count + 1`，并提升热度
- 成功返回（200）：单个文章对象（字段同 5.1 的 results 项）

---

### 5.3 创建文章

- 路径：`POST /api/blog/posts`
- 权限逻辑：必须登录
- 请求参数：
  - `title` string 必填
  - `content` string 必填
  - `status` string 选填：`draft` / `reviewing` / `cantpub` / `published`
  - `category` number 选填（不传将自动使用默认分区）
  - `tag_ids` number[] 选填
- 说明：`slug` 由后端根据 `title` 自动生成（唯一）
- 分区规则：文章必须有分区，不允许为 `null`；系统始终保留默认分区。
- 权限补充：
  - 普通用户创建时：
    - 传 `status=draft`（或不传）可保存草稿
    - 其他状态请求会被自动转为 `reviewing`
  - 管理员可直接设置任意状态
- 成功返回（201）：创建后的文章对象

---

### 5.4 更新文章

- 路径：`PUT /api/blog/posts/{id}`
- 权限逻辑：仅作者本人或超级管理员
- 请求参数：同 5.3
- 权限补充：
  - 普通用户更新时：
    - 仅“修改草稿并保持草稿”时状态仍为 `draft`
    - 其余更新（含发布、修改 `cantpub` 文章）状态会自动转为 `reviewing`
  - 管理员可直接设置任意状态
- 成功返回（200）：更新后的文章对象

---

### 5.5 局部更新文章

- 路径：`PATCH /api/blog/posts/{id}`
- 权限逻辑：仅作者本人或超级管理员
- 请求参数：同 5.3（可只传部分）
- 权限补充：同 5.4
- 成功返回（200）：更新后的文章对象

---

### 5.6 删除文章

- 路径：`DELETE /api/blog/posts/{id}`
- 权限逻辑：仅作者本人或超级管理员
- 成功返回（204）：空响应体

---

### 5.7 赞同文章

- 路径：`POST /api/blog/posts/{id}/agree`
- 权限逻辑：必须登录
- 请求参数：无
- 说明：幂等，重复请求不会重复点赞
- 成功返回（200）：

```json
{
  "agree_count": 5,
  "agreed": true
}
```

---

### 5.8 取消赞同文章

- 路径：`DELETE /api/blog/posts/{id}/agree`
- 权限逻辑：必须登录
- 请求参数：无
- 成功返回（200）：

```json
{
  "agree_count": 4,
  "agreed": false
}
```

---

## 6. 评论模块

### 6.1 评论列表（扁平）

- 路径：`GET /api/blog/comments`
- 权限逻辑：公开可读
- 查询参数：
  - `post` number 选填，按文章筛选
  - `author` number 选填，按评论作者用户 ID 筛选
  - `category` number 选填，按评论所属文章的分区 ID 筛选
  - `tag` number 选填，按评论所属文章的标签 ID 筛选
  - `parent` number 选填，默认不传时返回一级评论（`parent` 为空）
  - `page` number 选填
  - `page_size` number 选填
  - `sort` string 选填：
    - `latest_interaction`（默认）
    - `latest_published`
    - `most_liked`
    - `hot`
- 可见性逻辑：
  - 匿名：仅 `status=published` 且 `is_public=true`
  - 普通登录：`status=published 且 is_public=true` + 自己的任意状态评论
  - 超管：全部
- 成功返回（200，分页）：

```json
{
  "count": 20,
  "next": null,
  "previous": null,
  "results": [
    {
      "id": 3,
      "post": 1,
      "author": {
        "id": 2,
        "username": "tom",
        "level": 1
      },
      "content": "写得很好",
      "status": "published",
      "is_public": true,
      "like_count": 2,
      "reply_count": 5,
      "hot_score": 8.5,
      "last_interacted_at": "2026-03-26T10:40:00+08:00",
      "parent": null,
      "created_at": "2026-03-26T10:35:00+08:00",
      "updated_at": "2026-03-26T10:40:00+08:00"
    }
  ]
}
```

---

### 6.2 评论详情

- 路径：`GET /api/blog/comments/{id}`
- 权限逻辑：公开可读（但受可见性过滤）
  - 匿名：仅可访问 `status=published` 且 `is_public=true` 的评论
  - 普通登录：可访问公开已发布评论 + 自己的任意状态评论
  - 超管：可访问全部评论
- 路径参数：
  - `id` number 评论 ID
- 成功返回（200）：单个评论对象（字段同 6.1 的 `results` 项）

---

### 6.3 树形评论列表

- 路径：`GET /api/blog/comments/tree`
- 权限逻辑：公开可读（同 6.1 可见性规则）
- 查询参数：
  - `post` number 必填
  - `page` number 选填（分页对象是一级评论）
  - `page_size` number 选填
  - `sort` string 选填（同 6.1）
- 返回说明：
  - `results` 为一级评论分页结果
  - 每个评论节点有 `replies`（递归子回复）
  - 每个评论节点都有 `reply_count`（当前可见范围内直接回复数）
- 成功返回（200，分页）：

```json
{
  "count": 2,
  "next": null,
  "previous": null,
  "results": [
    {
      "id": 3,
      "post": 1,
      "author": {
        "id": 2,
        "username": "tom",
        "level": 1
      },
      "content": "写得很好",
      "status": "published",
      "is_public": true,
      "like_count": 2,
      "reply_count": 1,
      "hot_score": 8.5,
      "last_interacted_at": "2026-03-26T10:40:00+08:00",
      "parent": null,
      "created_at": "2026-03-26T10:35:00+08:00",
      "updated_at": "2026-03-26T10:40:00+08:00",
      "replies": [
        {
          "id": 8,
          "post": 1,
          "author": {
            "id": 3,
            "username": "alice",
            "level": 1
          },
          "content": "同意",
          "status": "published",
          "is_public": true,
          "like_count": 0,
          "reply_count": 0,
          "hot_score": 5.0,
          "last_interacted_at": "2026-03-26T10:41:00+08:00",
          "parent": 3,
          "created_at": "2026-03-26T10:41:00+08:00",
          "updated_at": "2026-03-26T10:41:00+08:00",
          "replies": []
        }
      ]
    }
  ]
}
```

---

### 6.4 创建评论

- 路径：`POST /api/blog/comments`
- 权限逻辑：必须登录
- 请求参数：
  - `post` number 必填
  - `content` string 必填
  - `status` string 选填：`pending` / `published` / `rejected`（默认 `published`）
  - `is_public` boolean 选填，默认 true
  - `parent` number 选填（用于回复评论）
- 约束：
  - `parent` 必须属于同一篇文章
  - `parent` 不能是自身
  - 普通用户创建评论时，`is_public` 只能为 `true`
  - 普通用户创建评论时，状态会被自动设为 `pending`
- 成功返回（201）：创建后的评论对象

---

### 6.5 更新评论

- 路径：`PUT /api/blog/comments/{id}`
- 权限逻辑：仅评论作者或超级管理员
- 请求参数：同 6.4
- 约束：普通用户不能把评论从 `is_public=false` 修改为 `true`
  - 普通用户更新评论后，状态会自动保持/重置为 `pending`
- 成功返回（200）：更新后的评论对象

---

### 6.6 局部更新评论

- 路径：`PATCH /api/blog/comments/{id}`
- 权限逻辑：仅评论作者或超级管理员
- 请求参数：同 6.4（可部分）
- 约束：普通用户不能把评论从 `is_public=false` 修改为 `true`
  - 普通用户更新评论后，状态会自动保持/重置为 `pending`
- 成功返回（200）：更新后的评论对象

---

### 6.7 删除评论

- 路径：`DELETE /api/blog/comments/{id}`
- 权限逻辑：仅评论作者或超级管理员
- 成功返回（204）：空响应体

---

### 6.8 点赞评论

- 路径：`POST /api/blog/comments/{id}/like`
- 权限逻辑：必须登录
- 请求参数：无
- 说明：幂等，重复请求不会重复点赞
- 成功返回（200）：

```json
{
  "like_count": 3,
  "liked": true
}
```

---

### 6.9 取消点赞评论

- 路径：`DELETE /api/blog/comments/{id}/like`
- 权限逻辑：必须登录
- 请求参数：无
- 成功返回（200）：

```json
{
  "like_count": 2,
  "liked": false
}
```

---

## 7. 前端联调建议

1. 登录后保存 Cookie，后续请求带上 Cookie 才能命中登录态接口。
2. 列表页统一使用分页参数，避免一次拉全量数据。
3. 评论区优先使用 `tree` 接口渲染首屏，再按需懒加载某层的扁平接口。
4. 文章列表可按业务场景切换 `sort`：
   - 首页推荐：`hot`
   - 最新页：`latest_published`
   - 热门页：`most_liked` 或 `most_viewed`

---

## 8. 统一搜索模块

### 8.1 统一搜索

- 路径：`GET /api/blog/search`
- 权限逻辑：公开可读
- 查询参数：
  - `q` string 必填，搜索关键词
  - `scope` string 选填，默认 `article`：
    - `article`：仅搜索文章标题 + 正文
    - `comment`：仅搜索评论内容
  - `category` number 选填，按文章分区 ID 限定搜索范围
  - `tag` number 选填，按标签 ID 限定搜索范围
  - `sort` string 选填，默认 `latest_interaction`：
    - `latest_interaction`
    - `latest_published`
    - `most_liked`
    - `most_viewed`（仅文章结果有效，评论按最新互动回退）
    - `hot`
  - 文章结果分页参数：
    - `post_page` number（默认 1）
    - `post_page_size` number（默认 10，最大 50）
  - 评论结果分页参数：
    - `comment_page` number（默认 1）
    - `comment_page_size` number（默认 10，最大 50）

- 可见性逻辑：
  - 匿名：文章仅 `published`；评论仅 `published 且 is_public=true`
  - 普通登录：文章为 `published + 自己的文章`；评论为 `published 且 is_public=true` + 自己的评论
  - 超管：文章和评论全部可见

- 成功返回（200）：

```json
{
  "query": "django",
  "scope": "article",
  "sort": "hot",
  "posts": {
    "count": 12,
    "next": "http://127.0.0.1:8000/api/blog/search?q=django&scope=article&sort=hot&post_page=2",
    "previous": null,
    "results": [
      {
        "id": 1,
        "title": "Django 实战",
        "slug": "django-practice",
        "content": "...",
        "status": "published",
        "author": {
          "id": 2,
          "username": "tom",
          "level": 1
        },
        "category": 1,
        "category_name": "后端",
        "tags_detail": [],
        "published_at": "2026-03-26T10:20:00+08:00",
        "view_count": 123,
        "agree_count": 20,
        "hot_score": 77.5,
        "last_interacted_at": "2026-03-26T11:30:00+08:00",
        "created_at": "2026-03-26T10:10:00+08:00",
        "updated_at": "2026-03-26T11:30:00+08:00"
      }
    ]
  },
  "comments": {
    "count": 34,
    "next": "http://127.0.0.1:8000/api/blog/search?q=django&scope=article&sort=hot&comment_page=2",
    "previous": null,
    "results": [
      {
        "id": 3,
        "post": 1,
        "author": {
          "id": 3,
          "username": "alice",
          "level": 1
        },
        "content": "这篇 django 文章不错",
        "status": "published",
        "is_public": true,
        "like_count": 9,
        "reply_count": 2,
        "hot_score": 21.0,
        "last_interacted_at": "2026-03-26T11:20:00+08:00",
        "parent": null,
        "created_at": "2026-03-26T11:00:00+08:00",
        "updated_at": "2026-03-26T11:20:00+08:00"
      }
    ]
  }
}
```

- 参数错误返回（400）示例：

```json
{
  "detail": "q 参数必填。"
}
```

---

### 8.2 审核队列（管理员专用）

- 路径：`GET /api/blog/review-queue`
- 权限逻辑：仅管理员可访问（`IsAdminUser`）
- 用途：返回当前所有待审核内容
  - 文章：`status=reviewing`
  - 评论：`status=pending`
- 成功返回（200）：

```json
{
  "posts": [
    {
      "id": 11,
      "title": "待审核文章",
      "slug": "pending-review",
      "content": "...",
      "status": "reviewing",
      "author": {
        "id": 2,
        "username": "tom",
        "level": 1
      },
      "category": 1,
      "category_name": "后端",
      "tags_detail": [],
      "published_at": null,
      "view_count": 0,
      "agree_count": 0,
      "hot_score": 10.0,
      "last_interacted_at": "2026-03-26T10:00:00+08:00",
      "created_at": "2026-03-26T10:00:00+08:00",
      "updated_at": "2026-03-26T10:00:00+08:00"
    }
  ],
  "comments": [
    {
      "id": 23,
      "post": 1,
      "author": {
        "id": 3,
        "username": "alice",
        "level": 1
      },
      "content": "待审核评论",
      "status": "pending",
      "is_public": true,
      "like_count": 0,
      "reply_count": 0,
      "hot_score": 5.0,
      "last_interacted_at": "2026-03-26T10:00:00+08:00",
      "parent": null,
      "created_at": "2026-03-26T10:00:00+08:00",
      "updated_at": "2026-03-26T10:00:00+08:00"
    }
  ]
}
```

---

## 9. 通知模块

通知由系统在关键互动动作中自动生成，目前包括：

- 文章被赞同
- 文章收到评论
- 评论被回复
- 评论被点赞

### 9.1 通知列表

- 路径：`GET /api/notifications`
- 权限逻辑：必须登录，仅返回当前登录用户通知
- 查询参数：
  - `page` number 选填
  - `page_size` number 选填
- 成功返回（200，分页）：

```json
{
  "count": 2,
  "next": null,
  "previous": null,
  "results": [
    {
      "id": 10,
      "recipient": {
        "id": 2,
        "username": "tom",
        "level": 1
      },
      "actor": {
        "id": 3,
        "username": "alice",
        "level": 1
      },
      "type": "comment_reply",
      "title": "你的评论收到回复",
      "content": "alice 回复了你的评论",
      "post_id": 1,
      "comment_id": 8,
      "is_read": false,
      "created_at": "2026-03-26T12:00:00+08:00",
      "read_at": null
    }
  ]
}
```

---

### 9.2 获取未读数量

- 路径：`GET /api/notifications/unread-count`
- 权限逻辑：必须登录，仅统计当前登录用户
- 成功返回（200）：

```json
{
  "unread_count": 5
}
```

---

### 9.3 标记单条通知为已读

- 路径：`POST /api/notifications/{id}/read`
- 权限逻辑：必须登录，且该通知必须属于当前登录用户
- 请求参数：无
- 成功返回（200）：返回已更新后的通知对象（`is_read=true`）

---

### 9.4 全部标记为已读

- 路径：`POST /api/notifications/read-all`
- 权限逻辑：必须登录，仅更新当前登录用户未读通知
- 请求参数：无
- 成功返回（200）：

```json
{
  "updated": 5
}
```

---

## 10. 维护规则

- 本文件（`font.md`）是唯一前端接口文档。
- 接口/字段/权限发生变化时，必须同步更新本文档。
- `api.md` 已弃用并删除，不再维护。