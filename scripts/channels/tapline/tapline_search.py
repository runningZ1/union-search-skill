import argparse
import json
import os
from typing import Any, Callable, Dict, List, Optional, Tuple

import requests
from dotenv import load_dotenv

load_dotenv(os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))), ".env"))

DEFAULT_BASE_URL = "https://api.tapline.sh"
# Tapline 按 User-Agent 统计来自本项目的请求
USER_AGENT = "union-search-skill"
DEFAULT_SOURCE = "youtube"


def _map_youtube_result(item: Dict[str, Any]) -> Dict[str, Any]:
    return {
        "title": item.get("title"),
        "href": item.get("url"),
        "body": item.get("description") or "",
        "published_time_text": item.get("published_time_text"),
        "thumbnail": item.get("thumbnail"),
        "channel": item.get("channel"),
        "view_count": item.get("view_count"),
    }


def _map_google_maps_result(item: Dict[str, Any]) -> Dict[str, Any]:
    website = item.get("website") or {}
    return {
        "title": item.get("name"),
        "href": item.get("url"),
        "body": item.get("address") or "",
        "website": website.get("url"),
        "rating": item.get("rating"),
        "review_count": item.get("review_count"),
    }


def _map_tiktok_user(item: Dict[str, Any]) -> Dict[str, Any]:
    handle = item.get("unique_id")
    return {
        "title": f"{item.get('nickname') or handle} (@{handle})",
        "href": f"https://www.tiktok.com/@{handle}",
        "body": item.get("signature") or "",
        "follower_count": item.get("follower_count"),
    }


def _map_instagram_post(item: Dict[str, Any]) -> Dict[str, Any]:
    caption = (item.get("caption") or {}).get("text") or ""
    handle = (item.get("author") or {}).get("handle")
    return {
        "title": caption.strip().splitlines()[0] if caption.strip() else f"@{handle}",
        "href": item.get("url"),
        "body": caption,
        "author": handle,
    }


def _map_linkedin_job(item: Dict[str, Any]) -> Dict[str, Any]:
    company = (item.get("company") or {}).get("name")
    return {
        "title": item.get("title"),
        "href": item.get("url"),
        "body": " · ".join(part for part in (company, item.get("location")) if part),
        "publish_date": item.get("postedDate"),
        "company": company,
    }


def _map_facebook_video(item: Dict[str, Any]) -> Dict[str, Any]:
    reel = item.get("reel")
    if reel:
        description = reel.get("description") or ""
        return {
            "title": description.strip().splitlines()[0] if description.strip() else reel.get("url"),
            "href": reel.get("url"),
            "body": description,
            "view_count": reel.get("view_count"),
            "thumbnail": reel.get("thumbnail_url"),
        }
    post = item.get("post") or {}
    text = post.get("text") or ""
    return {
        "title": post.get("title") or (text.strip().splitlines()[0] if text.strip() else post.get("url")),
        "href": post.get("url"),
        "body": text,
    }


# source -> (接口路径, 关键词参数名, 结果数组字段, 字段映射)
SOURCES: Dict[str, Tuple[str, str, str, Callable[[Dict[str, Any]], Dict[str, Any]]]] = {
    "youtube": ("/v1/youtube/search", "query", "results", _map_youtube_result),
    "google_maps": ("/v1/google-maps/search", "query", "results", _map_google_maps_result),
    "tiktok": ("/v1/tiktok/search/users", "query", "users", _map_tiktok_user),
    "instagram": ("/v1/instagram/search/popular", "query", "posts", _map_instagram_post),
    "facebook_videos": ("/v1/facebook/videos/search", "query", "results", _map_facebook_video),
    "linkedin_jobs": ("/v1/linkedin/jobs/search", "keywords", "jobs", _map_linkedin_job),
}


class TaplineSearchClient:
    """Tapline 搜索客户端，接口文档 https://api.tapline.sh/openapi.json"""

    ENGINE_NAME = "tapline"
    ENGINE_DISPLAY_NAME = "Tapline"
    REQUIRES_API_KEY = True

    def __init__(self, api_key: Optional[str] = None, base_url: Optional[str] = None):
        self.api_key = api_key or os.environ.get("TAPLINE_API_KEY")
        if not self.api_key:
            raise ValueError("Tapline API Key 未配置，请设置 TAPLINE_API_KEY 环境变量")

        self.base_url = (base_url or os.environ.get("TAPLINE_BASE_URL") or DEFAULT_BASE_URL).rstrip("/")
        self.session = requests.Session()
        self.session.headers.update({
            "X-API-Key": self.api_key,
            "Accept": "application/json",
            "User-Agent": USER_AGENT,
        })

    def search(
        self,
        query: str,
        max_results: Optional[int] = None,
        source: Optional[str] = None,
        timeout: int = 30,
    ) -> List[Dict[str, Any]]:
        if not query.strip():
            raise ValueError("搜索关键词不能为空")

        source = source or DEFAULT_SOURCE
        if source not in SOURCES:
            raise ValueError(f"source 只能是 {', '.join(SOURCES)}")
        path, query_param, results_field, map_result = SOURCES[source]

        response = self.session.get(f"{self.base_url}{path}", params={query_param: query.strip()}, timeout=timeout)
        if response.status_code != 200:
            detail = response.text.strip()[:500]
            raise RuntimeError(f"Tapline 搜索请求失败：HTTP {response.status_code} {detail}")

        payload = response.json()
        raw_results = payload.get(results_field)
        if not isinstance(raw_results, list):
            raise RuntimeError(f"Tapline 响应缺少 {results_field} 字段：{str(payload)[:500]}")

        results = []
        for item in raw_results:
            mapped = map_result(item)
            if not mapped.get("href") or not mapped.get("title"):
                continue
            results.append({**mapped, "engine": self.ENGINE_NAME, "source": source})
        return results[:max_results] if max_results is not None else results

    def format_results(self, results: List[Dict[str, Any]], query: str) -> str:
        output = [
            f"🔍 {self.ENGINE_DISPLAY_NAME}: {query}",
            f"📊 找到 {len(results)} 条结果",
            "",
        ]
        for i, item in enumerate(results, 1):
            output.append(f"[{i}] {item.get('title', '')}")
            output.append(f"    🔗 {item.get('href', '')}")
            if item.get("publish_date"):
                output.append(f"    📅 {item['publish_date']}")
            if item.get("body"):
                body = item["body"]
                output.append(f"    📝 {body[:200]}{'...' if len(body) > 200 else ''}")
            output.append("")
        return "\n".join(output)


def search_tapline(
    query: str,
    max_results: Optional[int] = None,
    api_key: Optional[str] = None,
    **kwargs,
) -> List[Dict[str, Any]]:
    client = TaplineSearchClient(api_key=api_key, base_url=kwargs.pop("base_url", None))
    return client.search(query=query, max_results=max_results, **kwargs)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Tapline 平台搜索：YouTube 视频、Google 地图地点、TikTok 账号、Instagram 帖子、Facebook 视频、LinkedIn 职位")
    parser.add_argument("query", help="搜索关键词")
    parser.add_argument("-m", "--max-results", type=int, default=None, help="结果数量上限，默认保留接口返回的全部条目")
    parser.add_argument("--source", choices=tuple(SOURCES), default=DEFAULT_SOURCE, help="搜索来源，默认 youtube")
    parser.add_argument("--api-key", help="Tapline API Key（优先于环境变量）")
    parser.add_argument("--base-url", help="接口地址，默认 https://api.tapline.sh")
    parser.add_argument("--timeout", type=int, default=30, help="请求超时秒数")
    parser.add_argument("--json", action="store_true", help="JSON 输出")

    args = parser.parse_args()

    client = TaplineSearchClient(api_key=args.api_key, base_url=args.base_url)
    results = client.search(
        query=args.query,
        max_results=args.max_results,
        source=args.source,
        timeout=args.timeout,
    )

    if args.json:
        print(json.dumps({"results": results}, ensure_ascii=False, indent=2))
    else:
        print(client.format_results(results, args.query))
