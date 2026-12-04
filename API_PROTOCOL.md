# API_PROTOCOL.md · 开放卡片协议与 Home Assistant 接入规范

> **设计目标**：让任何拥有 Home Assistant、NAS、拓竹 3D 打印机、股票脚本或微信/短信自动化的用户，只需让 AI 阅读本文件，30 秒即可将自定义数据推送到「渣宝屏保助手」，**外观自动融合当前主题（中式暗夜 / 现代白板）与屏幕分辨率**。

默认服务监听在设备局域网 `http://<设备IP>:8899`。

---

## 1. 健康检查与设备信息

`GET /api/v1/health`

返回示例：
```json
{
  "ok": true,
  "app": "ZhaBaoScreenSaver",
  "version": "0.1.0",
  "theme": "door",
  "city": "长沙",
  "cards_count": 4,
  "mem_used_mb": 26
}
```

---

## 2. 推送自定义卡片（核心扩展接口 · 万物皆可上屏）

`POST /api/v1/cards/{card_id}`  
`Content-Type: application/json`

- `{card_id}`：自定义英文标识（如 `ha_consumables`、`bambu_x2d`、`stock_watch`），重复推送同 ID 自动覆盖更新。
- 删除卡片：`DELETE /api/v1/cards/{card_id}`。

### 请求体 Schema（4 种极简原语）

```json
{
  "title": "全屋耗材雷达",
  "subtitle": "Home Assistant 实时同步",
  "priority": 10,
  "ttl_sec": 3600,
  "items": [
    {
      "type": "progress",
      "label": "客厅空净滤芯",
      "value": "68%",
      "percent": 68,
      "level": "ok"
    },
    {
      "type": "progress",
      "label": "石头扫地机边刷",
      "value": "12%",
      "percent": 12,
      "level": "warn"
    },
    {
      "type": "kv",
      "label": "洗碗机漂洗剂",
      "value": "缺料",
      "level": "crit"
    },
    {
      "type": "metric",
      "label": "当前总功率",
      "value": "482 W",
      "level": "ok"
    }
  ]
}
```

| 字段 | 说明 | 可选值 |
|---|---|---|
| `title` | 卡片标题（≤12 字最佳） | 字符串 |
| `subtitle` | 副标题（可选） | 字符串 |
| `priority` | 排序权重（越小越靠前） | 整数，默认 `50` |
| `ttl_sec` | 过期秒数（超时自动标灰过期） | 整数，默认 `86400` |
| `items[].type` | 行组件类型 | `kv` / `progress` / `metric` / `alert` |
| `items[].level` | 状态着色 | `ok`（绿）/ `warn`（橙）/ `crit`（红）/ `muted`（灰） |

---

## 3. 水电燃气快捷 Webhook（适合 iPhone 快捷指令 / 短信转发）

`POST /api/v1/utility`

```json
{
  "type": "electricity",
  "balance": 128.50,
  "month_usage": "312 kWh",
  "month_cost": 186.40,
  "auto_pay": true
}
```

- `type`：`electricity`（电费）/ `gas`（燃气）/ `water`（水费）。
- 可单独只传 `balance`，看板自动按日均推算可撑天数并变色预警。

---

## 4. Home Assistant 原生直连配置

`POST /api/v1/config`

无需额外脚本时，直接向设备写入 HA 地址与实体即可定时拉取 `/api/states`：

```json
{
  "ha_enabled": true,
  "ha_url": "http://192.168.1.10:8123",
  "ha_token": "你的HA长期访问令牌",
  "ha_entities": [
    "sensor.living_room_filter_life",
    "sensor.door_lock_battery"
  ]
}
```

---

## 5. 整屏远程拉图模式（兼容高级自定义渲染端）

`POST /api/v1/config`

```json
{
  "render_mode": "remote_image",
  "remote_image_url": "http://192.168.1.10:8124/panel.png",
  "refresh_sec": 30
}
```

- 切回单机自绘模式：设置 `"render_mode": "local"`。
