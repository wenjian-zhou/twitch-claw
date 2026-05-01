# 任务

爬取 Twitch 直播数据，积累历史数据库。

# 方案决策

- **方案**：实时采集积累历史数据（方案 A），使用官方 Helix API + IRC 聊天
- **规模**：大批量主播（成百上千）
- **技术栈**：Python 3（使用系统 Python，不创建虚拟环境）
- **轮询频率**：每 2 分钟记录一次观众数快照
- **输出格式**：CSV/JSON 文件，按日期分文件，追加写入
- **主播发现**：按分类自动发现（Just Chatting、热门游戏等），动态扩充主播池
- **Chat 采集**：按观众数阈值过滤（>200 观众才加入 IRC），节省连接资源

# 架构概览

```
发现模块 → API 轮询模块 → 写入模块 (CSV)
         → Chat 采集模块 ↗
```

1. **发现模块**：按分类（Just Chatting、热门游戏等）查询在线主播，动态扩充主播池
2. **API 轮询模块**：每 2 分钟对在线主播记录观众数快照
3. **Chat 采集模块**：对观众数 >200 的在线主播通过 IRC 匿名加入聊天，统计弹幕数据
4. **联播检测**：调用 GET /shared_chat/session 检测 Stream Together
5. **写入模块**：数据按 `data/{date}/` 结构落盘为 CSV

# 数据产出

| 文件 | 内容 |
|------|------|
| streams_{date}.csv | 每场直播汇总（peak_viewers, avg_viewers, chat 统计等） |
| viewers_{date}.csv | 观众数时序快照（timestamp, viewer_count） |
| chat_stats_{date}.csv | 弹幕统计窗口（message_count, unique_chatters, emote_count） |
| collaborations_{date}.csv | 联播记录（session_id, host, participants） |

# 可爬取的数据

| 数据 | 来源 | 说明 |
|------|------|------|
| 实时观众数 | Helix GET /streams | 可获取瞬时观众数，无法拿峰值/平均（通过快照自行计算） |
| 直播元信息 | Helix GET /streams | 标题、游戏、开始时间、语言、标签 |
| 弹幕统计 | IRC 聊天 | 消息数、发言人数、表情使用 |
| 联播检测 | Helix GET /shared_chat/session | 参与频道列表、会话 ID |
| 送礼/订阅 | 不可获取 | 需要主播 OAuth 授权 |
