import argparse
import json
import os
import re
from typing import Any, Dict, List, Optional

import requests
from dotenv import load_dotenv

load_dotenv(os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))), ".env"))

API_ENDPOINT = "https://www.searchapi.io/api/v1/search"
# Google 没有结果时，接口在 error 字段返回这句话，状态仍为 Success
NO_RESULTS_ERROR = "Google didn't return any results."
# 部分结果的 link 是 Google 跳转地址，不是来源站点地址
REDIRECT_PREFIX = "https://www.google.com/goto?"


class SearchApiClient:
    """SearchApi Google 网页搜索客户端，接口文档 https://www.searchapi.io/docs/google"""

    ENGINE_NAME = "searchapi"
    ENGINE_DISPLAY_NAME = "SearchApi Google 搜索"
    REQUIRES_API_KEY = True

    def __init__(self, api_key: Optional[str] = None):
        self.api_key = (api_key or os.environ.get("SEARCHAPI_API_KEY") or "").strip()
        if not self.api_key:
            raise ValueError("SearchApi API Key 未配置，请设置 SEARCHAPI_API_KEY 环境变量")
        if not re.fullmatch(r"[!-~]+", self.api_key):
            raise ValueError("SEARCHAPI_API_KEY 含有空格、换行或非 ASCII 字符，请重新复制")

        self.session = requests.Session()
        self.session.headers.update({"Authorization": f"Bearer {self.api_key}", "Accept": "application/json"})

    def search(
        self,
        query: str,
        max_results: Optional[int] = None,
        page: int = 1,
        gl: Optional[str] = None,
        hl: Optional[str] = None,
        location: Optional[str] = None,
        time_period: Optional[str] = None,
        timeout: int = 30,
    ) -> List[Dict[str, Any]]:
        if not query.strip():
            raise ValueError("搜索关键词不能为空")

        params: Dict[str, Any] = {"engine": "google", "q": query.strip(), "page": page}
        for name, value in (("gl", gl), ("hl", hl), ("location", location), ("time_period", time_period)):
            if value:
                params[name] = value

        response = self.session.get(API_ENDPOINT, params=params, timeout=timeout)
        if response.status_code != 200:
            raise RuntimeError(f"SearchApi 搜索请求失败：HTTP {response.status_code}")

        results = self._parse(response.json())
        return results[:max_results] if max_results is not None else results

    def _parse(self, payload: Dict[str, Any]) -> List[Dict[str, Any]]:
        status = (payload.get("search_metadata") or {}).get("status")
        error = payload.get("error")
        # 先看状态与 error，再看结果：未完成的搜索也会返回 HTTP 200，不能当作零条结果
        if status != "Success":
            raise RuntimeError(f"SearchApi 搜索未完成：search_metadata.status 为 {status!r}")
        if error == NO_RESULTS_ERROR:
            return []
        if error:
            raise RuntimeError("SearchApi 响应包含 error 字段，搜索失败")

        raw_results = payload.get("organic_results") or []
        results = []
        for item in raw_results:
            url = (item.get("link") or "").strip()
            if not url:
                continue
            title = (item.get("title") or url).strip()
            # 少数条目没有 domain，此时用 source（站点名称）
            site = (item.get("domain") or item.get("source") or "").strip().removeprefix("www.")
            result = {
                "title": title,
                "href": url,
                "body": (item.get("snippet") or "").strip(),
                "engine": self.ENGINE_NAME,
                "site_name": site,
                "publish_date": item.get("date"),
                "position": item.get("position"),
            }
            if url.startswith(REDIRECT_PREFIX):
                result["link_type"] = "redirect"
                # 跳转地址看不出来源站点，写进标题
                if site:
                    result["title"] = f"{title} ({site})"
            results.append(result)
        if raw_results and not results:
            raise RuntimeError("SearchApi 返回的结果都缺少 link 字段")
        return results

    def format_results(self, results: List[Dict[str, Any]], query: str) -> str:
        output = [
            f"🔍 {self.ENGINE_DISPLAY_NAME}: {query}",
            f"📊 找到 {len(results)} 条结果",
            "",
        ]
        for i, item in enumerate(results, 1):
            output.append(f"[{i}] {item['title']}")
            output.append(f"    🔗 {item['href']}")
            if item["site_name"]:
                output.append(f"    📰 来源：{item['site_name']}")
            if item["publish_date"]:
                output.append(f"    📅 {item['publish_date']}")
            if item["body"]:
                body = item["body"]
                output.append(f"    📝 {body[:200]}{'...' if len(body) > 200 else ''}")
            output.append("")
        return "\n".join(output)


def search_searchapi(
    query: str,
    max_results: Optional[int] = None,
    api_key: Optional[str] = None,
    **kwargs,
) -> List[Dict[str, Any]]:
    client = SearchApiClient(api_key=api_key)
    return client.search(query=query, max_results=max_results, **kwargs)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="SearchApi Google 网页搜索（需要 SEARCHAPI_API_KEY）")
    parser.add_argument("query", help="搜索关键词")
    parser.add_argument("-m", "--max-results", type=int, default=None, help="结果数量上限，默认保留当前页全部结果")
    parser.add_argument("--page", type=int, default=1, help="页码，从 1 开始")
    parser.add_argument("--gl", help="国家/地区代码，如 us、cn")
    parser.add_argument("--hl", help="界面语言代码，如 en、zh-cn")
    parser.add_argument("--location", help="搜索位置，如 \"New York, NY\"")
    parser.add_argument("--time-period", help="时间范围：last_hour、last_day、last_week、last_month、last_year")
    parser.add_argument("--api-key", help="SearchApi API Key（优先于环境变量）")
    parser.add_argument("--timeout", type=int, default=30, help="请求超时秒数")
    parser.add_argument("--json", action="store_true", help="JSON 输出")

    args = parser.parse_args()

    client = SearchApiClient(api_key=args.api_key)
    results = client.search(
        query=args.query,
        max_results=args.max_results,
        page=args.page,
        gl=args.gl,
        hl=args.hl,
        location=args.location,
        time_period=args.time_period,
        timeout=args.timeout,
    )

    if args.json:
        print(json.dumps({"results": results}, ensure_ascii=False, indent=2))
    else:
        print(client.format_results(results, args.query))
