# SearchApi Google 搜索

通过 [SearchApi](https://www.searchapi.io) 的 `engine=google` 接口获取 Google 网页搜索结果，返回标题、链接、摘要、来源站点与日期。SearchApi 与 SerpAPI、Serper 是不同服务，Key 不通用。

## 配置

在项目根目录的 `.env` 文件中添加（必填）：

```bash
SEARCHAPI_API_KEY=your_searchapi_api_key_here
```

API Key 在 [searchapi.io](https://www.searchapi.io) 控制台获取，接口说明见 [官方文档](https://www.searchapi.io/docs/google)。账号限制以控制台为准。

## 使用示例

```bash
# 基础搜索
python scripts/channels/searchapi/searchapi_search.py "sqlite wal mode" -m 5

# 指定国家、语言与时间范围
python scripts/channels/searchapi/searchapi_search.py "python asyncio" --gl us --hl en --time-period last_year

# JSON 输出
python scripts/channels/searchapi/searchapi_search.py "sqlite wal mode" --json

# 统一入口
python union_search_cli.py platform searchapi "sqlite wal mode" --limit 5
python union_search_cli.py platform searchapi "python asyncio" --param time_period=last_year --param page=2
```

## 参数说明

| 参数 | 说明 | 默认值 |
|------|------|--------|
| `query` | 搜索关键词（必需） | - |
| `-m, --max-results` | 结果数量上限，在本地截取当前页 | 当前页全部结果 |
| `--page` | 页码，从 1 开始；每次只请求一页 | 1 |
| `--gl` | 国家/地区代码，如 `us`、`cn` | 不发送 |
| `--hl` | 界面语言代码，如 `en`、`zh-cn` | 不发送 |
| `--location` | 搜索位置，如 `New York, NY` | 不发送 |
| `--time-period` | `last_hour`、`last_day`、`last_week`、`last_month`、`last_year` | 不发送 |
| `--api-key` | API Key（优先于环境变量） | - |
| `--timeout` | 请求超时秒数 | 30 |
| `--json` | JSON 输出 | 否 |

## Google 跳转链接

部分结果的链接是 `https://www.google.com/goto?url=…`，不是来源站点地址。脚本原样保留链接，在标题末尾加上来源站点，并设置 `link_type: redirect`。这类链接无法与其他渠道返回的同一页面按地址合并。

输出字段见[输出结果分析](output-analysis.md)。
