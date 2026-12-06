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
  "version": "1.1.0",
  "theme": "door",
  "city": "长沙",
  "province": "湖南",
  "render_mode": "local",
  "water_city": "changsha",
  "water_auto": true,
  "water_stale": false,
  "cards_count": 4,
  "mem_used_mb": 26
}
```

- `water_city`：当前水务适配器代码（如 `changsha` / `manual`）。
- `water_auto`：是否已开启分城水务免登自动抓取。
- `water_stale`：最近一次自动抓取是否失败（为 `true` 时看板保留上次有效水费余额，并显示「数据陈旧」角标）。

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
| `items[].badge` | 行标签旁的轻量状态角标（v1.1 可选） | 如 `"数据陈旧"`（自动适配三套主题） |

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
- 推送 `water` 有效余额时会自动清除 `water_stale`（数据陈旧）状态。

---

## 3.5 分城水务免登自动抓取（v1.1 新增）

### 查询已内置支持的水务城市

`GET /api/v1/water/adapters`

返回示例：
```json
{
  "ok": true,
  "adapters": [
    {
      "code": "changsha",
      "name": "长沙（长沙水业 · 免登自动）",
      "auto": true,
      "hint": "6-20位纯数字户号（如 123456789）"
    },
    {
      "code": "manual",
      "name": "其他城市（手动/推送）",
      "auto": false,
      "hint": "当前城市暂不支持自动抓取，可手动填写或通过外部推送写入"
    }
  ]
}
```

### 实时测试抓取（不落盘、脱敏返回）

`POST /api/v1/water/test`

```json
{
  "water_city": "changsha",
  "water_meter_no": "123456789"
}
```

- 若已保存户号，可省略 `water_meter_no` 直接复用本机私有户号测试。
- 成功返回（绝不回显完整户号）：
  ```json
  {
    "ok": true,
    "city": "changsha",
    "meter_masked": "12***89",
    "balance": 128.45,
    "raw_balance": 128.45,
    "owe_amt": 0.0
  }
  ```
- 失败返回友好提示（如 `户号长度需为 6-20 位纯数字` / `查无此户，请核对户号` / `网络超时，请检查联网`）。

### 水务配置写入与陈旧状态字段（`GET/POST /api/v1/config`）

| 字段 | 方向 | 说明 |
|---|---|---|
| `water_city` | 读写 | 水务城市代码：`changsha` / `manual`（其他未适配城市自动归一为 `manual`） |
| `water_meter_no` | **仅写** | 纯数字水表户号；仅存应用私有文件 `MODE_PRIVATE`，**`GET /api/v1/config` 绝不回显明文** |
| `water_meter_clear` | 仅写 | 传 `true` 可主动清除已保存户号 |
| `water_meter_configured` | 只读 | 布尔值，表示本机是否已保存户号 |
| `water_meter_masked` | 只读 | 脱敏展示前 2 后 2 位（如 `12***89`） |
| `water_auto_supported` / `water_auto_active` | 只读 | 当前城市是否支持自动抓取 / 自动抓取是否已激活 |
| `water_stale` | 只读 | 布尔值；自动抓取失败降级时为 `true`，看板保留上次有效水费余额并挂「数据陈旧」角标，恢复成功后自动清零 |
| `water_last_success_ms` | 只读 | 最近一次成功同步时间戳（毫秒） |
| `water_last_error` | 只读 | 最近一次失败原因摘要（已脱敏，成功后自动清空） |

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
