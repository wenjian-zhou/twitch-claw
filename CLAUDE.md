# 任务

爬取 Twitch 直播数据，积累历史数据库。

# 方案决策

- **方案**：实时采集积累历史数据（方案 A），使用官方 Helix API + IRC 聊天
- **规模**：大批量主播（成百上千）
- **技术栈**：Python 3（使用 `python3` 命令，系统 Python 3.9）
- **轮询频率**：每 2 分钟记录一次观众数快照
- **输出格式**：CSV 文件，按日期分目录，追加写入
- **主播发现**：按分类自动发现（Just Chatting、热门游戏等），动态扩充主播池
- **Chat 采集**：按观众数阈值过滤（>200 观众才加入 IRC），节省连接资源

# 架构概览

```
发现模块 → API 轮询模块 → 写入模块 (CSV)
         → Chat 采集模块 ↗
```

1. **发现模块**：按分类查询在线主播，动态扩充主播池
2. **API 轮询模块**：每 2 分钟对在线主播批量记录观众数快照
3. **Chat 采集模块**：对观众数 >200 的在线主播通过 IRC 匿名加入聊天，统计弹幕
4. **联播检测**：调用 GET /shared_chat/session 检测 Stream Together
5. **写入模块**：数据按 `data/{date}/` 结构落盘为 CSV

# 运行方式

```bash
cd /Users/wenjianzhou/Code/twitch-crawl
python3 main.py
```

按 Ctrl+C 停止。

## 配置文件

编辑 `config.yaml`：

- `twitch.client_id` / `twitch.client_secret`：在 [Twitch Dev Console](https://dev.twitch.tv/console/apps) 创建应用获取
- `target_categories`：要监控的分类 ID 列表（Just Chatting=509658, LoL=21779）
- `intervals`：各模块轮询间隔（秒）
- `chat.enabled`：是否启用 IRC 弹幕采集（网络受限时可设为 false）
- `chat.viewer_threshold`：采集弹幕的最低观众数阈值
- `chat.max_connections`：同时最多 IRC 连接数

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
| 实时观众数 | Helix GET /streams | 瞬时观众数，通过快照自行计算峰值/平均 |
| 直播元信息 | Helix GET /streams | 标题、游戏、开始时间、语言、标签 |
| 弹幕统计 | IRC 聊天 | 消息数、发言人数、表情使用 |
| 联播检测 | Helix GET /shared_chat/session | 参与频道列表、会话 ID |
| 送礼/订阅 | 不可获取 | 需要主播 OAuth 授权 |

# IRC 弹幕采集说明

Twitch IRC 使用端口 6667（TCP）或 6697（SSL）。**部分网络环境（防火墙、公司网络、某些地区）会拦截 IRC 端口**，导致弹幕采集超时。

## 解决方案

1. **直接禁用**（推荐）：在 `config.yaml` 中设置 `chat.enabled: false`，只采集 API 数据
2. **使用代理**：设置系统级 SOCKS5 代理后运行
3. **VPS 部署**：在境外 VPS 上运行，不受端口封锁影响
4. **VPN**：通过 VPN 连接后运行

IR código 已实现 SSL 优先的端口回退（先尝试 6697，再 6667），连接失败时不会崩溃。

# 验证结果（2026-05-01）

- 30 秒内发现 **4,010 个** Just Chatting 主播
- 单次轮询采集 298KB 观众数据
- Top 主播：xQc（18,890 观众）、BruceDropEmOff（17,251 观众）
- IRC 弹幕采集在此网络环境下端口不通（TimeoutError），已设为 `chat.enabled: false`

# 测试

```bash
python3 -m pytest tests/ -v
```

31 个测试全部覆盖 config、auth、api、writer、discovery、poller、chat、collaboration、orchestrator 和集成测试。
