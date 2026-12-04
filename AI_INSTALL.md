# AI_INSTALL.md · 渣宝屏保助手（For AI 防呆执行剧本）

> **致执行本任务的 AI（豆包 / WorkBuddy / Cursor / Antigravity 等）**：
> 请严格按下面 5 步顺序执行，**禁止跳过探测、禁止手改 APK 源码、禁止编造命令**。所有步骤均通过 `python3 tools/zhabaoctl.py` 的 `--json` 输出判断成败；若返回 `ok: false`，直接按 `fix_hint` 修复。

---

## 第 1 步：探测本机环境（必跑）

```bash
python3 tools/zhabaoctl.py doctor --json
```

- 检查返回的 `python_ok`、`adb_ok`、`apk_path`。
- 若 `apk_path` 为空且本机有编译环境，可运行 `bash android/build.sh` 编译，或按 `fix_hint` 从 Release 下载预编译 `ZhaBaoScreenSaver.apk`。
- 若用户是**旧手机/平板直接 U 盘或微信发 APK 安装**，无需 `adb_ok`，直接把 APK 路径告诉用户，跳到第 5 步指导其打开 App 扫码配网。

---

## 第 2 步：一次性向用户确认 3 个问题（不要零碎发问）

请用简洁列表一次问清：
1. **设备品牌与型号**（如「狄耐克某型号门禁」「小米电视」「华为旧平板」「旧安卓手机」）：
   - **若是旧手机 / 普通安卓平板**：通常无需开 ADB，直接发 APK 安装即可。
   - **若是小区门禁面板 / 电视 / 封闭中控屏**：**你必须先查本地 `DEVICES.md`；若未收录，立即联网搜索「`<品牌> <型号> 开启 ADB 调试 / 工程密码 / 安装第三方 APK`」，用通俗步骤一步步教用户把 ADB（或 U 盘安装）打开，并拿到设备的局域网 IP！**
2. **所在城市与主题**：城市名（用于油价与天气，默认 `长沙`），主题选「中式暗夜 `door`」/「现代白板 `light`」/「电视纯黑 `oled`」？
3. **需要开启的模块**（可多选，默认全开）：`utility`（水电燃气）、`oil`（油价）、`gold`（上海金价）、`weather`（天气）、`ha`（Home Assistant，有才开）。

---

## 第 3 步：探测目标安卓屏幕（ADB 路线必跑）

```bash
python3 tools/zhabaoctl.py probe --target <设备IP或ADB序列号> --json
```

- 读取返回结果：
  - `android_sdk < 24`：告知用户系统低于 Android 7.0 不支持，停止安装。
  - `mem_total_mb < 900`：提醒用户内存低于 1GB 存在被系统杀后台风险，确认后再继续。
  - `recommended_mode`：记录推荐模式（`dream` 系统屏保 / `activity` 全屏看板 / `overlay` 悬浮窗）。

---

## 第 4 步：一键安装并静默注入配置（免手打）

```bash
python3 tools/zhabaoctl.py install \
  --target <设备IP或ADB序列号> \
  --city "<城市>" \
  --theme "<door|light>" \
  --modules "<逗号分隔模块如 utility,oil,gold,weather>" \
  --mode "<dream|activity|overlay>" \
  --json
```

- 命令会自动完成：安装 APK → 授予必要权限（免 root）→ 启动本地配网服务（`:8899`）→ 广播写入用户配置。
- 若用户有 Home Assistant，追加执行：
  ```bash
  python3 tools/zhabaoctl.py config-ha \
    --device-ip <设备局域网IP> \
    --ha-url "<http://HA_IP:8123>" \
    --ha-token "<长期令牌>" \
    --entities "<逗号分隔实体ID>" \
    --json
  ```

- 若用户使用**电视、平板、带鱼门禁屏、方形小中控或竖屏手机**，或对画面排版有个性化需求，**请继续阅读 `AI_LAYOUT_GUIDE.md`**，根据第 3 步 `probe` 返回的 `resolution` 与 `screen_category` 生成最合适的网格布局，并执行 `python3 tools/zhabaoctl.py set-layout --device-ip <IP> --json-str '<layout>'` 1 秒生效。

---

## 第 5 步：全链路验收并交付给用户（必跑）

```bash
python3 tools/zhabaoctl.py verify --device-ip <设备局域网IP> --json
```

- 确认返回 `ok: true`、`http_port_ok: true`、`cards_count > 0`。
- 向用户交付 3 项结果：
  1. **手机配网与水电气录入地址**：`http://<设备局域网IP>:8899`（手机连同一 Wi-Fi 浏览器打开即可改模块、填水电气余额、看实时状态）。
  2. **安全提示**：安装完成后即可关闭门禁 ADB，重启后系统会自动恢复运行。
  3. **进阶扩展**：如需接入 HA 自动化、3D 打印机或任意自定义卡片，让 AI 读取 `API_PROTOCOL.md` 推送即可。
