# Tapline 输出结果分析

## 容量表与结果留样

| 官方单次上限 | 模块默认 | 分页 | `limit` 作用 |
| --- | --- | --- | --- |
| 按接口一页，不接受条数参数 | 取第一页全部条目 | 单次 GET，不分页 | 只在本地截取 |

资料核对日期：2026-12-05，来源 [Tapline OpenAPI](https://api.tapline.sh/openapi.json)。实测：`duckdb` 的 `youtube` 20 条、`tiktok` 10 条、`instagram` 12 条、`facebook_videos` 7 条；`coffee berlin` 的 `google_maps` 20 条；`data engineer` 的 `linkedin_jobs` 10 条。

真实查询留样（`tapline_search.py "duckdb" -m 1 --json`，`thumbnail` 已去掉查询参数）：

```json
{
  "results": [
    {
      "title": "DuckDB in 100 Seconds",
      "href": "https://www.youtube.com/watch?v=uHm6FEb2Re4",
      "body": "Learn the basics of DuckDB - an in-process, analytical database optimized for OLAP workloads. It's lightweight, portable and ...",
      "published_time_text": "1y ago",
      "thumbnail": "https://i.ytimg.com/vi/uHm6FEb2Re4/hq720.jpg",
      "channel": "Fireship",
      "view_count": 547234,
      "engine": "tapline",
      "source": "youtube"
    }
  ]
}
```

## 请求

- `GET https://api.tapline.sh<路径>?<关键词参数>=<关键词>`，请求头 `X-API-Key` 与 `User-Agent: union-search-skill`

| `source` | 路径 | 关键词参数 | 结果数组 |
| --- | --- | --- | --- |
| `youtube` | `/v1/youtube/search` | `query` | `results` |
| `google_maps` | `/v1/google-maps/search` | `query` | `results` |
| `tiktok` | `/v1/tiktok/search/users` | `query` | `users` |
| `instagram` | `/v1/instagram/search/popular` | `query` | `posts` |
| `facebook_videos` | `/v1/facebook/videos/search` | `query` | `results` |
| `linkedin_jobs` | `/v1/linkedin/jobs/search` | `keywords` | `jobs` |

非 200 响应或缺少结果数组时脚本抛错退出，不做重试或切换来源。

## 字段

脚本 `--json` 输出 `{results:array<object>}`。缺少链接或标题的条目被跳过。所有条目含 `engine`（固定 `tapline`）与 `source`。

| `source` | `title` | `href` | `body` | 其他字段 |
| --- | --- | --- | --- | --- |
| `youtube` | `title` | `url` | `description` | `published_time_text`（相对时间文本）、`thumbnail`、`channel`、`view_count` |
| `google_maps` | `name` | `url` | `address` | `website`、`rating`、`review_count` |
| `tiktok` | `nickname (@unique_id)` | `https://www.tiktok.com/@<unique_id>` | `signature` | `follower_count` |
| `instagram` | 说明文字首行，为空时 `@<handle>` | `url` | `caption.text` | `author` |
| `facebook_videos` | `reel.description` 首行；帖子为 `post.title` 或 `post.text` 首行 | `reel.url` 或 `post.url` | `reel.description` 或 `post.text` | reel 含 `view_count`、`thumbnail` |
| `linkedin_jobs` | `title` | `url` | `company.name · location` | `publish_date`（`postedDate`）、`company` |
