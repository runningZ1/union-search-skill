# Tapline Search

一个 API Key 按关键词搜索 YouTube 视频、Google 地图地点、TikTok 账号、Instagram 帖子、Facebook 视频与 LinkedIn 职位，结果统一为标题、链接与摘要。

## 功能特性

- `--source` 选择来源：`youtube`（默认）、`google_maps`、`tiktok`、`instagram`、`facebook_videos`、`linkedin_jobs`
- YouTube 含频道、播放量与缩略图；Google 地图含地址、官网与评分；TikTok 含粉丝数；LinkedIn 含公司、地点与发布日期
- 每次调用取一页，不分页

## 配置

在项目根目录的 `.env` 文件中添加：

```bash
TAPLINE_API_KEY=your_tapline_api_key_here
# 默认 https://api.tapline.sh
TAPLINE_BASE_URL=
```

API Key 在 [Tapline 控制台](https://tapline.sh/dashboard) 创建，接口说明见 [OpenAPI 文档](https://api.tapline.sh/openapi.json)。每次调用消耗 credits，各接口单价见接口文档；余额查询 `/v1/account/credits` 不消耗 credits。

## 使用示例

```bash
# YouTube 视频（默认来源）
python scripts/channels/tapline/tapline_search.py "duckdb" -m 10

# Google 地图地点
python scripts/channels/tapline/tapline_search.py "coffee berlin" --source google_maps --json

# LinkedIn 职位
python scripts/channels/tapline/tapline_search.py "data engineer" --source linkedin_jobs

# 统一入口
python union_search_cli.py platform tapline "duckdb" --limit 5
python union_search_cli.py platform tapline "duckdb" --param source=instagram
```

## 参数说明

| 参数 | 说明 | 默认值 |
|------|------|--------|
| `query` | 搜索关键词（必需） | - |
| `-m, --max-results` | 结果数量上限，本地截取 | 接口返回的全部条目 |
| `--source` | `youtube`、`google_maps`、`tiktok`、`instagram`、`facebook_videos`、`linkedin_jobs` | youtube |
| `--api-key` | API Key（优先于环境变量） | - |
| `--base-url` | 接口地址 | https://api.tapline.sh |
| `--timeout` | 请求超时秒数 | 30 |
| `--json` | JSON 输出 | 否 |

输出字段见[输出结果分析](output-analysis.md)。
