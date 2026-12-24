# SearchApi 输出结果分析

## 容量表

| 模块默认 | 分页 | `limit` 作用 |
| --- | --- | --- |
| 请求第 1 页，每页最多 10 条自然结果 | 每次只请求 `page` 指定的一页，不自动翻页 | 只在本地截取，不改变请求 |

资料核对日期：2026-12-23，来源 [SearchApi Google Search API](https://www.searchapi.io/docs/google)。

真实查询留样（`searchapi_search.py "sqlite wal mode" -m 4 --json`，摘取两条，跳转地址已截断）：

```json
{
  "results": [
    {
      "title": "Write-Ahead Logging (Write-Ahead Logging) - 开发者手册",
      "href": "https://cloud.tencent.com/developer/section/1420456",
      "body": "The persistence of WAL mode means that applications can be converted to using SQLite in WAL mode without making any changes to the application ...",
      "engine": "searchapi",
      "site_name": "cloud.tencent.com",
      "publish_date": "Dec 18, 2017",
      "position": 2
    },
    {
      "title": "Transaction modes - High Performance SQLite (databaseschool.com)",
      "href": "https://www.google.com/goto?url=CAESgQEBxCJF16l2EA_U0ztF4AQBxIduFNFoBf8a…",
      "body": "WAL Mode Behavior: In Write-Ahead Logging (WAL) mode—which is recommended— IMMEDIATE and EXCLUSIVE function identically.",
      "engine": "searchapi",
      "site_name": "databaseschool.com",
      "publish_date": null,
      "position": 4,
      "link_type": "redirect"
    }
  ]
}
```

## 请求与失败判断

- `GET https://www.searchapi.io/api/v1/search`，请求头 `Authorization: Bearer <key>`
- 固定参数 `engine=google`、`q`、`page`；可选 `gl`、`hl`、`location`、`time_period`

以下情况脚本抛错退出，不重试，也不切换来源；错误信息不含 Key 和响应正文：

- HTTP 状态不是 200
- `search_metadata.status` 不是 `Success`
- 响应含 `error`，且不是 Google 没有结果的提示
- 有结果条目，但全部缺少 `link`

`error` 为 `Google didn't return any results.` 且状态为 `Success` 时，表示搜索完成但没有结果，输出 `{"results": []}`。

## 字段

| 字段 | 类型与缺省 | 接口映射及含义 |
| --- | --- | --- |
| `title` | 非空 string | `organic_results[].title`，为空时用 `link`；跳转链接在末尾加 ` (site_name)` |
| `href` | 非空 string | `link`；缺少 `link` 的条目被跳过 |
| `body` | string，缺失时 `""` | `snippet` |
| `engine` | string，固定 `searchapi` | 本地补充 |
| `site_name` | string，缺失时 `""` | `domain` 去掉 `www.`；没有 `domain` 时用 `source` |
| `publish_date` | string 或 `null` | `date` 原值，如 `Dec 18, 2017` 或 `2 years ago`，未转换为 ISO 8601 |
| `position` | integer 或 `null` | `position`，搜索结果中的位置 |
| `link_type` | 仅跳转链接有，固定 `redirect` | `href` 以 `https://www.google.com/goto?` 开头时设置 |

其他条目字段、其他结果分区和顶层元数据不输出。
