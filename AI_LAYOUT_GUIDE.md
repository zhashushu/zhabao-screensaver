# AI_LAYOUT_GUIDE.md · 教 AI 为任意安卓屏幕自主排版

> **致执行排版的 AI（豆包 / WorkBuddy / Cursor / Antigravity 等）**：
> 「渣宝屏保助手」内置了**声明式网格布局引擎（Bento Grid）**。你不需要改任何 APK 代码，只需根据 `zhabaoctl probe` 测出的分辨率、屏幕形态和用户观看距离，生成一份 `layout` JSON，调用 `zhabaoctl set-layout`（或 `POST /api/v1/layout`）即可 1 秒生效。

---

## 1. 排版 5 条黄金铁律（必读）

1. **先看观看距离定字号（`font_scale`）**：
   - **电视（2–4 米观看）**：`font_scale` 设 `1.35 ~ 1.6`，单屏最多放 **3–4 张卡片**，每张卡最多 3 行数据，主题优先选 `oled`（纯黑防烧屏）或 `door`。
   - **平板 / 桌面副屏（0.6–1.2 米）**：`font_scale` 设 `1.0 ~ 1.15`，推荐 3–6 张卡片，适合 12 列或 6 列 Bento 不等宽网格（重要卡片占宽格）。
   - **门禁面板 / 墙面中控（0.4–0.8 米）**：`font_scale` 设 `0.95 ~ 1.1`，重点把「水电燃气」和「告警」放视觉黄金区（左上或最左）。
   - **4 寸方形小中控（≤540px）**：`font_scale` 设 `0.85`，单屏最多 **1–2 张核心卡**，切忌塞 4 张卡导致文字挤成一团。
   - **竖屏旧手机**：`grid_cols: 1` 或 `2`，上下流式排列，重要卡片占满整宽（`col_span = grid_cols`）。
2. **禁止格子重叠与越界**：
   - 网格左上角坐标为 `(col: 0, row: 0)`。
   - 必须满足：`col + col_span <= grid_cols` 且 `row + row_span <= grid_rows`。
   - 调用 `python3 tools/zhabaoctl.py set-layout` 会**自动校验是否重叠/越界**，若返回 `ok: false` 请直接按 `fix_hint` 修正。
3. **重点信息给大格（视觉主次）**：
   - 水电燃气（3 行进度条）适合给 **宽格或高格**；天气/金价/油价（大字指标）适合放 **小格**。
4. **卡片 ID 对齐**：
   - 内置卡片 ID：`utility`（水电燃气）、`market`（油价与金价）、`weather`（天气）、`ha_direct`（HA 直连）；外部推送卡片用推送时的 `{card_id}`。
   - 未写进 `slots` 的卡片会自动隐藏（若 `slots` 为空数组，则退回引擎自动均分排版）。
5. **用户一句话改排版**：
   - 当用户说“字太小”“把水电放左边占一半”“换成电视大字模式”时，直接修改 `layout` JSON 并重新下发即可。

---

## 2. 布局 JSON 完整字段说明

```json
{
  "theme": "door",
  "font_scale": 1.0,
  "header_style": "bar",
  "grid_cols": 6,
  "grid_rows": 2,
  "slots": [
    { "card_id": "utility", "col": 0, "row": 0, "col_span": 3, "row_span": 2 },
    { "card_id": "market",  "col": 3, "row": 0, "col_span": 3, "row_span": 1 },
    { "card_id": "weather", "col": 3, "row": 1, "col_span": 3, "row_span": 1 }
  ]
}
```

| 字段 | 说明 | 可选值 / 范围 |
|---|---|---|
| `theme` | 视觉主题 | `door`（中式暗夜）/ `light`（现代白板）/ `oled`（电视纯黑防烧屏） |
| `font_scale` | 全局字号倍率 | `0.75` ~ `1.8`（默认 `1.0`） |
| `header_style` | 顶部时间栏样式 | `bar`（标准顶栏）/ `compact`（超紧凑顶栏）/ `none`（隐藏顶栏） |
| `grid_cols` / `grid_rows` | 逻辑网格列数与行数 | 整数 `1` ~ `12` |
| `slots` | 每个卡片的位置与跨度 | 留空 `[]` 表示启用引擎默认自适应 |

---

## 3. 五大典型屏幕现成模板（AI 可直接抄作业微调）

### 模板 A：客厅电视（1920×1080 / 4K，远距离大字 + 防烧屏）
```json
{
  "theme": "oled",
  "font_scale": 1.45,
  "header_style": "bar",
  "grid_cols": 2,
  "grid_rows": 2,
  "slots": [
    { "card_id": "utility", "col": 0, "row": 0, "col_span": 1, "row_span": 2 },
    { "card_id": "market",  "col": 1, "row": 0, "col_span": 1, "row_span": 1 },
    { "card_id": "weather", "col": 1, "row": 1, "col_span": 1, "row_span": 1 }
  ]
}
```

### 模板 B：横屏平板 / Pad（1280×800 / 2560×1600，Bento 不等宽）
```json
{
  "theme": "door",
  "font_scale": 1.05,
  "header_style": "bar",
  "grid_cols": 6,
  "grid_rows": 2,
  "slots": [
    { "card_id": "utility",   "col": 0, "row": 0, "col_span": 3, "row_span": 2 },
    { "card_id": "market",    "col": 3, "row": 0, "col_span": 3, "row_span": 1 },
    { "card_id": "weather",   "col": 3, "row": 1, "col_span": 3, "row_span": 1 }
  ]
}
```

### 模板 C：超宽带鱼门禁屏（如 1920×515，单行多列）
```json
{
  "theme": "door",
  "font_scale": 1.0,
  "header_style": "compact",
  "grid_cols": 10,
  "grid_rows": 1,
  "slots": [
    { "card_id": "utility", "col": 0, "row": 0, "col_span": 4, "row_span": 1 },
    { "card_id": "market",  "col": 4, "row": 0, "col_span": 3, "row_span": 1 },
    { "card_id": "weather", "col": 7, "row": 0, "col_span": 3, "row_span": 1 }
  ]
}
```

### 模板 D：4 寸方形中控屏（480×480 / 720×720，克制聚焦）
```json
{
  "theme": "door",
  "font_scale": 0.9,
  "header_style": "compact",
  "grid_cols": 1,
  "grid_rows": 2,
  "slots": [
    { "card_id": "utility", "col": 0, "row": 0, "col_span": 1, "row_span": 1 },
    { "card_id": "weather", "col": 0, "row": 1, "col_span": 1, "row_span": 1 }
  ]
}
```

### 模板 E：竖屏旧手机（1080×2400，上下流式）
```json
{
  "theme": "door",
  "font_scale": 1.05,
  "header_style": "bar",
  "grid_cols": 2,
  "grid_rows": 3,
  "slots": [
    { "card_id": "utility", "col": 0, "row": 0, "col_span": 2, "row_span": 1 },
    { "card_id": "market",  "col": 0, "row": 1, "col_span": 2, "row_span": 1 },
    { "card_id": "weather", "col": 0, "row": 2, "col_span": 2, "row_span": 1 }
  ]
}
```

---

## 4. 下发命令（带自动防重叠校验）

```bash
python3 tools/zhabaoctl.py set-layout \
  --device-ip <设备局域网IP> \
  --json-str '<上方layout JSON>' \
  --json
```
