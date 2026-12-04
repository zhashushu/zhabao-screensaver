# AI_INSTALL.md · 渣宝屏保助手（For AI 防呆执行剧本）

> **致执行本任务的 AI（豆包 / WorkBuddy / Cursor / Antigravity 等）**：
> 请严格按下面 5 步顺序执行，**禁止跳过探测、禁止手改 APK 源码、禁止编造命令**。所有步骤均通过 `python3 tools/zhabaoctl.py` 的 `--json` 输出判断成败；若返回 `ok: false`，直接按 `fix_hint` 修复。

---

## 第 1 步：探测本机环境（必跑）

```bash
python3 tools/zhabaoctl.py doctor --json
```

- 检查返回的 `python_ok`、`adb_ok`、`apk_path`。
- 若 `apk_path` 为空且本机有编译环境，可运行 `bash android/build.sh` 编译，或从 GitHub Releases 下载预编译 `ZhaBaoScreenSaver.apk`。
- 若用户是**旧手机/平板直接 U 盘或微信发 APK 安装**，无需 `adb_ok`，直接把 APK 路径告诉用户，装好后继续按第 2 步环境档位配置。

---

## 第 2 步：一次性向用户确认 4 个问题（含 NAS / HA 分流，不要零碎发问）

请用简洁列表一次问清：
1. **设备品牌与型号**（如「狄耐克门禁」「小米电视」「华为旧平板」「旧安卓手机」）：
   - **旧手机 / 普通平板**：通常无需 ADB，直接发 APK 安装即可。
   - **门禁面板 / 电视 / 封闭中控屏**：**先查 `DEVICES.md`；未收录则立即联网搜索「`<品牌> <型号> 开启 ADB 调试 / 工程密码 / 安装第三方 APK`」，手把手教用户打开 ADB 或 U 盘安装，并拿到设备局域网 IP！**
2. **家里有没有 7×24 开机的 NAS 或 Home Assistant？（关键分流）**
   - `L1`：都没有（纯单机模式，手机扫码填水电气，油价/金价/天气自动拉）
   - `L2`：只有 NAS（群晖/飞牛/威联通/极空间等，可跑轻量定时脚本推自定义卡片）
   - `L3`：只有 Home Assistant（屏幕原生直连 HA API 显示耗材/电量/传感器）
   - `L4`：NAS + HA 都有（满血版：支持多卡片聚合推送或 NAS 高定整屏 PNG 远程拉图）
3. **所在城市与主题**：城市名（用于油价与天气），主题选 `door`（中式暗夜）/ `light`（现代白板）/ `oled`（电视纯黑防烧屏）？
4. **想显示的模块**（默认全开）：`utility`（水电燃气）、`oil`（油价）、`gold`（上海金价）、`weather`（天气）、`ha`（有 HA 再开）。

---

## 第 3 步：探测目标安卓屏幕（ADB 路线必跑）

```bash
python3 tools/zhabaoctl.py probe --target <设备IP或ADB序列号> --json
```

- `android_sdk < 24`：告知用户低于 Android 7.0 不支持，停止安装。
- `mem_total_mb < 900`：提醒内存低于 1GB 有被杀后台风险，确认后再继续。
- 记录 `recommended_mode`（`dream` 系统屏保 / `activity` 全屏看板 / `overlay` 悬浮窗）与 `resolution`。

---

## 第 4 步：安装 APK 并按 L1–L4 分支配置

### 4.1 通用装包（全部档位必做）

```bash
python3 tools/zhabaoctl.py install \
  --target <设备IP或ADB序列号> \
  --city "<城市>" \
  --theme "<door|light|oled>" \
  --modules "<逗号分隔如 utility,oil,gold,weather>" \
  --mode "<dream|activity|overlay>" \
  --json
```

### 4.2 按用户环境档位执行分支（L2 / L3 / L4 必读 `docs/NAS_AND_HA_GUIDE.md`）

- **L1（纯单机）**：直接跳第 4.3 步调排版；交付 `http://<设备IP>:8899` 扫码录入水电气（可选 iPhone 快捷指令自动推 `/api/v1/utility`）。
- **L2（有 NAS，无 HA）**：
  1. 提醒用户在路由器把安卓屏幕绑定**固定局域网 IP**（防重启变 IP 推丢）。
  2. 将 `tools/nas_pusher_example.py` 放到 NAS，按 `docs/NAS_AND_HA_GUIDE.md` 填好 `DEVICE_IP` 并挂定时任务（群晖计划任务 / Cron / Docker），先跑 `--once` 实测卡片上屏。
- **L3（有 HA，无 NAS）**：
  1. 引导用户打开 HA 左下角头像 →「安全」→ 生成「长期访问令牌」，提供 `HA_URL` 与令牌（**令牌绝不落入公开文件或仓库**）。
  2. **强制实体自动发现（绝不让用户手抄 entity_id）**：先调用 `GET <HA_URL>/api/states` 筛选电池、滤芯、门锁、扫地机、水电气、温湿度实体，翻译成中文清单让用户勾选确认。
  3. 用勾选的实体执行原生直连：
     ```bash
     python3 tools/zhabaoctl.py config-ha \
       --device-ip <设备局域网IP> \
       --ha-url "<http://HA_IP:8123>" \
       --ha-token "<长期令牌>" \
       --entities "<勾选后的逗号分隔实体ID>" \
       --json
     ```
- **L4（NAS + HA 满血版）**：
  - 同样提醒路由器绑定屏幕静态 IP，并按 `docs/NAS_AND_HA_GUIDE.md` 让用户二选一：
    - **方案 A（推荐 · 零渲染多卡片聚合）**：用 `tools/nas_pusher_example.py` 同时拉取 HA 实体 + NAS 健康状态，按类别分多张卡片推到 `/api/v1/cards/{card_id}`，自动融合三套主题。
    - **方案 B（高定整屏拉图）**：若用户已有自研整屏 PNG 渲染脚本跑在 NAS，调用 `POST /api/v1/config` 设 `render_mode: "remote_image"` 与 `remote_image_url`，每 30 秒拉图上屏。

### 4.3 多屏自主排版

- 读取 `AI_LAYOUT_GUIDE.md`，按第 3 步 `probe` 返回的 `resolution` 与观看距离生成 Bento `layout` JSON，执行 `python3 tools/zhabaoctl.py set-layout --device-ip <IP> --json-str '<layout>'` 1 秒生效。

---

## 第 5 步：全链路验收并交付给用户（必跑）

```bash
python3 tools/zhabaoctl.py verify --device-ip <设备局域网IP> --json
```

- 确认返回 `ok: true`、`http_port_ok: true`、`cards_count > 0`。
- 向用户交付 3 项结果：
  1. **手机配网与状态地址**：`http://<设备局域网IP>:8899`（同一 Wi-Fi 浏览器打开）。
  2. **安全提示**：装完即可关闭门禁 ADB，重启后屏保自动恢复；如用到 HA 令牌，确认仅保存在设备与用户本地受控环境。
  3. **自定义扩展**：以后想加股票、快递、3D 打印机等任意卡片，让 AI 读取 `API_PROTOCOL.md` 即可接入。
