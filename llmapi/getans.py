# llm_client.py
import requests
from icecream import ic

# 从同目录的apikey.py导入配置
from .apikey import apis

def getans(prompt: str, max_tokens: int = 200,systempromt: str="nOne", api_name: str = "deepseek-chat") -> str:
    # ic(prompt, max_tokens)
    """
    发送提示词到LLM API并获取响应，允许限制返回的最大token数量。
    参数:
        - prompt: 用户提示词
        - max_tokens: 最大输出token数，默认200
    """
    
    # 检查配置 - 不检查，如果配置有问题就让它崩溃
    if api_name not in apis:
        raise ValueError(f"API '{api_name}' is not configured.")
    api_config = apis[api_name]
    api_url = api_config["api_url"]
    api_key = api_config["api_key"]
    api_model = api_config["api_model"]
    proxy_url = api_config["proxy_url"]
    # 准备请求头
    headers = {
        "Content-Type": "application/json",
        "Authorization": f"Bearer {api_key}"
    }
    
    # 准备请求数据。若 max_tokens 为 -1，则不在请求体中设置该字段（表示无限长/使用模型默认）。
    data = {
        "model": api_model,
        "messages": [
            {
                "role": "user",
                "content": prompt
            }
        ],
        "stream": False
    }
    if max_tokens != -1:
        data["max_tokens"] = max_tokens
    if systempromt != "nOne":
        data["messages"].insert(0, {"role": "system", "content": systempromt})

    # 配置代理 - 如果proxy_url是无效值就让它崩溃
    proxies = None
    if proxy_url != "-1":
        proxies = {"http": proxy_url, "https": proxy_url}
    
    # 发送请求 - 不处理任何异常，让它们直接抛出
    response = requests.post(
        url=api_url,
        headers=headers,
        json=data,
        proxies=proxies,
        timeout=60
    )
    
    # 不检查响应状态，让requests库抛出异常
    response.raise_for_status()

    # 解析响应 - 如果格式不对就让它崩溃
    result = response.json()
    
    # 提取返回的文本 - 如果字段不存在就让它崩溃
    return result["choices"][0]["message"]["content"]