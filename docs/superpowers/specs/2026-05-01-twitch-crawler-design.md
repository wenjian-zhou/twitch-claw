# Twitch 直播数据爬虫 — 设计文档

**日期**：2026-05-01
**状态**：待评审

## 目标

爬取 Twitch 直播间的观众数、弹幕互动、联播关系等数据，积累为可供分析的历史数据库。

## 约束

- 只能使用 Twitch 公开 API（Helix）和公开 IRC 接口
- **不可获取**：送礼/订阅/Bits 等需要主播 OAuth 授权的数据
- 大批量监控，资源有限（API rate limit、IRC 连接数）

## 架构

```
┌──────────────┐    ┌──────────────┐    ┌──────────────┐
│   Discovery   │    │    Poller    │    │ Chat Collector│
│  (category    │    │ (viewer count│    │ (IRC stats)  │
│   → streams)  │    │  snapshots)  │    │              │
└──────┬───────┘    └──────┬───────┘    └──────┬───────┘
       │                   │                   │
       └───────────────────┼───────────────────┘
                           ▼
                   ┌───────────────┐
                   │   Writer      │
                   │   CSV files   │
                   │  data/{date}/ │
                   └───────────────┘
```

## 模块设计

### 1. Discovery（发现模块）

- **输入**：配置的目标分类列表（如 Just Chatting=509658, LoL=21779 等）
- **频率**：每 5 分钟执行一次
- **逻辑**：
  1. 对每个目标分类，调用 `GET /helix/streams?game_id=xxx&first=100` 获取在线主播列表
  2. 去重后更新内存中的活跃主播池（active_streamers）
  3. 新出现的主播：创建 stream 记录、加入 Chat 采集（如果观众数 > 阈值）
  4. 下播的主播：标记 ended_at、汇总 stream 统计

### 2. Poller（观众数轮询模块）

- **频率**：每 2 分钟对活跃主播池轮询
- **API**：`GET /helix/streams?user_id=xxx`（批量查询，单次最多 100 个 user_id）
- **操作**：
  1. 批量查询所有在线主播的 viewer_count
  2. 将快照写入 `viewers_{date}.csv`：`timestamp, user_name, user_id, stream_id, viewer_count, game_name`
  3. 同时更新关联的 stream 记录的 peak_viewers / avg_viewers

### 3. Chat Collector（弹幕统计模块）

- **触发条件**：主播观众数 > 200（可配置）
- **连接方式**：匿名 IRC 连接（`irc.chat.twitch.tv:6667`），只读加入频道
- **限制**：匿名连接有速率限制（约 20 msg/30s），需要连接池管理
- **统计窗口**：每 2 分钟统计一次
  - message_count：窗口内消息总数
  - unique_chatters：发言人 ID 去重
  - emote_count：Twitch 表情出现次数
- **输出**：写入 `chat_stats_{date}.csv`

### 4. Collaboration Detector（联播检测模块）

- **API**：`GET /helix/shared_chat/session?broadcaster_id=<id>`
- **逻辑**：
  1. 对活跃主播池中每个主播检查是否在 shared_chat session 中
  2. 以 session_id 去重，同一 session 只记录一次
  3. 记录 host_broadcaster_id、participants 列表
- **输出**：写入 `collaborations_{date}.csv`

### 5. Writer（写入模块）

- **文件结构**：
  ```
  data/
  ├── 2026-05-01/
  │   ├── streams_2026-05-01.csv
  │   ├── viewers_2026-05-01.csv
  │   ├── chat_stats_2026-05-01.csv
  │   └── collaborations_2026-05-01.csv
  ```
- **策略**：追加模式（append），每次写入后 flush，跨天自动创建新目录和文件
- **格式**：CSV（逗号分隔，UTF-8 带表头）

## 数据 Schema

### streams_{date}.csv
```
stream_id, user_name, user_id, game_name, started_at, ended_at, peak_viewers, avg_viewers, total_chat_messages, unique_chatters, collaboration_session_id
```

### viewers_{date}.csv
```
timestamp, user_name, user_id, stream_id, viewer_count, game_name
```

### chat_stats_{date}.csv
```
timestamp, user_name, user_id, message_count, unique_chatters, emote_count
```

### collaborations_{date}.csv
```
session_id, timestamp, host_user_name, host_user_id, participant_names, participant_ids
```

## API Rate Limit 考量

- Twitch Helix App Access Token 限额：约 800 请求/分钟
- 假设监控 500 个在线主播：
  - Discovery：每 5 分钟约 5-10 次请求（几个分类 × 分页）
  - Poller：每次批量查询可请求 100 个 user，500 主播 = 5 次请求，每 2 分钟 = 150 次/小时 ≈ 2.5 次/分钟
  - Collaboration：500 主播轮询 = 500 次请求/次，需控制频率（如每 10 分钟执行）
- **结论**：API 限额充裕，主要瓶颈在 Collaboration 检测需节流

## 待实现的技术细节

- [ ] App Access Token 的 OAuth 流程和自动刷新
- [ ] IRC 匿名连接池管理（保持连接、重连、限速）
- [ ] 分类 ID 配置和读取（Twitch 游戏/分类 ID 映射）
- [ ] 主播池内存管理（活跃/非活跃切换、过期清理）
- [ ] 错误处理和重试策略
- [ ] 优雅退出（SIGTERM 保存当前状态）

## 非目标（本期不做）

- 送礼/订阅/Bits 统计（需要主播授权）
- Web 可视化面板
- 历史回填
- 实时告警
