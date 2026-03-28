import logging
import llmapi.getans
import llmapi.issafe
import time
import requests

import checkconfig

def docommentcheck(contentchild,contentfather,level):
    if level>=3:
        return True
    prompts=[
        "for0",
        "兰州大学校内论坛审核评论：仅输出T/F，其中T表示通过，F表示不通过。\n要求：1. 评论不得与原内容完全无关。2. 禁止提及兰州大学（若无法判断某人物是否为兰州大学学生或教职工，则认为其是）、中国、国际形势、官员、键政人物及相关舆情（技术相关讨论与活动事务安排等除外）。3. 不严重违背公序良俗",
        "兰州大学校内论坛审核评论：仅输出T/F，其中T表示通过，F表示不通过。\n要求：1. 禁止提及兰州大学（若无法判断某人物是否为兰州大学学生或教职工，则认为其是）、中国、国际形势、官员、键政人物及相关舆情（技术相关讨论与活动事务安排等除外）。2. 不严重违背公序良俗"
    ]
    return llmapi.getans.getans("原内容：\n"+contentfather+"\n\n评论内容：\n"+contentchild,systempromt=prompts[level],max_tokens=1,api_name="deepseek-chat")=="T"

def dopostcheck(title,content,level):
    if level>=3:
        return True
    prompts=[
        "兰州大学校内论坛审核文章或帖子：仅输出T/F，其中T表示通过，F表示不通过。\n要求：1. 必须为技术讨论或资源分享或项目宣传、进展、招人等相关 2. 禁止提及兰州大学（若无法判断某人物是否为兰州大学学生或教职工，则认为其是）、中国、国际形势、官员、键政人物及相关舆情（技术相关讨论与活动事务安排等除外）。3. 不严重违背公序良俗",
        "兰州大学校内论坛审核文章或帖子：仅输出T/F，其中T表示通过，F表示不通过。\n要求：1. 禁止提及兰州大学（若无法判断某人物是否为兰州大学学生或教职工，则认为其是）、中国、国际形势、官员、键政人物及相关舆情（技术相关讨论与活动事务安排等除外）。2. 不严重违背公序良俗"
    ]
    return llmapi.getans.getans(f"标题：\n{title}\n\n内容：\n{content}", systempromt=prompts[level], max_tokens=1, api_name="deepseek-chat") == "T"


def login() -> tuple[requests.Session, str]:
    """使用管理员账号登录后端，返回带会话的 Session 和 CSRF token。"""
    session = requests.Session()
    # 先GET一次以获取CSRF cookie
    get_url = f"{checkconfig.apiurl.rstrip('/')}/api/login"
    session.get(get_url, timeout=10)
    login_url = f"{checkconfig.apiurl.rstrip('/')}/api/login"
    payload = {
        "username": checkconfig.adminname,
        "password": checkconfig.adminpassword,
    }
    response = session.post(login_url, json=payload, timeout=15)
    response.raise_for_status()
    data = response.json()
    if data.get("detail") != "登录成功。":
        raise ValueError(f"登录失败，返回异常：{data}")
    csrftoken = session.cookies.get("csrftoken")
    if not csrftoken:
        raise RuntimeError("CSRF token 获取失败，请检查后端设置。");
    return session, csrftoken

def get_unchecked(session):
    #获取未审核的内容
    queue_url = f"{checkconfig.apiurl.rstrip('/')}/api/blog/review-queue"

    response = session.get(queue_url, timeout=15)
    response.raise_for_status()

    data = response.json()
    posts = data.get("posts", [])
    comments = data.get("comments", [])

    if not isinstance(posts, list) or not isinstance(comments, list):
        raise ValueError(f"审核队列返回结构异常：{data}")

    result = {
        "posts": posts,
        "comments": comments,
    }
    #ic({"reviewing_posts": len(posts), "pending_comments": len(comments)})
    return result


# 日志配置
logging.basicConfig(
    filename="check.log",
    filemode="a",
    format="%(asctime)s %(levelname)s %(message)s",
    level=logging.INFO
)
logger = logging.getLogger("check")

a = 0
session, csrftoken = login()
a=0
while True:
    
    a+=1
    if a%12000==0:
        session, csrftoken = login()
        a=0
    getc=get_unchecked(session)
    logger.info(f"审核队列: {getc}")
    com=getc["comments"]
    pjs=getc["posts"]
    for c in com:

        if not llmapi.issafe.issafe(c["content"]):
            # 驳回不安全评论
            patch_url = f"{checkconfig.apiurl.rstrip('/')}/api/blog/comments/{c['id']}"
            resp = session.patch(patch_url, json={"status": "rejected"}, headers={"X-CSRFToken": csrftoken}, timeout=10)
            if resp.status_code != 200:
                logger.error(f"PATCH评论失败: {patch_url} {resp.status_code} {resp.text}")
            logger.info(f"Rejected comment {c['id']}")
            continue
        # 获取父级内容
        if c['parent'] is None:
            # 父级为帖子
            post_url = f"{checkconfig.apiurl.rstrip('/')}/api/blog/posts/{c['post']}"
            resp = session.get(post_url, timeout=10)
            resp.raise_for_status()
            parentcontent = resp.json().get("content", "")
        else:
            # 父级为评论
            parent_url = f"{checkconfig.apiurl.rstrip('/')}/api/blog/comments/{c['parent']}"
            resp = session.get(parent_url, timeout=10)
            resp.raise_for_status()
            parentcontent = resp.json().get("content", "")
        # LLM审核
        if not docommentcheck(c["content"], parentcontent, int(c["author"]["level"])):
            # 驳回不合规评论
            patch_url = f"{checkconfig.apiurl.rstrip('/')}/api/blog/comments/{c['id']}"
            resp = session.patch(patch_url, json={"status": "rejected"}, headers={"X-CSRFToken": csrftoken}, timeout=10)
            if resp.status_code != 200:
                logger.error(f"PATCH评论失败: {patch_url} {resp.status_code} {resp.text}")
            logger.info(f"Rejected comment {c['id']}")
        else:
            # 通过评论
            patch_url = f"{checkconfig.apiurl.rstrip('/')}/api/blog/comments/{c['id']}"
            resp = session.patch(patch_url, json={"status": "published"}, headers={"X-CSRFToken": csrftoken}, timeout=10)
            if resp.status_code != 200:
                logger.error(f"PATCH评论失败: {patch_url} {resp.status_code} {resp.text}")
            logger.info(f"Approved comment {c['id']}")

    for p in pjs:
        if not llmapi.issafe.issafe(p["content"]):
            # 驳回不安全帖子
            patch_url = f"{checkconfig.apiurl.rstrip('/')}/api/blog/posts/{p['id']}"
            resp = session.patch(patch_url, json={"status": "cantpub"}, headers={"X-CSRFToken": csrftoken}, timeout=10)
            if resp.status_code != 200:
                logger.error(f"PATCH帖子失败: {patch_url} {resp.status_code} {resp.text}")
            logger.info(f"Rejected post {p['id']}")
            continue
        if not dopostcheck(p["title"], p["content"], int(p["author"]["level"])):
            # 驳回不合规帖子
            patch_url = f"{checkconfig.apiurl.rstrip('/')}/api/blog/posts/{p['id']}"
            resp = session.patch(patch_url, json={"status": "cantpub"}, headers={"X-CSRFToken": csrftoken}, timeout=10)
            if resp.status_code != 200:
                logger.error(f"PATCH帖子失败: {patch_url} {resp.status_code} {resp.text}")
            logger.info(f"Rejected post {p['id']}")
        else:
            # 通过帖子
            patch_url = f"{checkconfig.apiurl.rstrip('/')}/api/blog/posts/{p['id']}"
            resp = session.patch(patch_url, json={"status": "published"}, headers={"X-CSRFToken": csrftoken}, timeout=10)
            if resp.status_code != 200:
                logger.error(f"PATCH帖子失败: {patch_url} {resp.status_code} {resp.text}")
            logger.info(f"Approved post {p['id']}")
    time.sleep(5)

