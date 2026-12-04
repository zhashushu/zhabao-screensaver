# NAS 与 Home Assistant 进阶安装指引（L2 / L3 / L4 专属）

> **一句话原则**：安卓屏幕上始终只装同一个 **40 KB 原生 APK**。有 NAS 或 Home Assistant 的玩家，不需要改 APK，只需按自己家里的硬件组合选下面对应路线即可 5 分钟升级成满血家庭看板。

---

## 一、先确认你属于哪一档

| 档位 | 你家有什么 | 推荐接入方式 | 核心优势 |
|---|---|---|---|
| **L2** | 只有 NAS（群晖 / 飞牛 / 威联通 / 极空间 / 软路由 Linux） | NAS 跑 `tools/nas_pusher_example.py` 定时推卡片 | 7×24 推 NAS 状态、股票、行情、自建脚本数据 |
| **L3** | 只有 Home Assistant（树莓派 / N1 / 盒子 / 虚拟机） | APK 原生直连 HA `/api/states` | 零额外脚本，全屋滤芯、电量、门锁、温湿度自动上屏 |
| **L4** | NAS + Home Assistant 都有 | **方案 A**：NAS 聚合 HA + 自定义多卡片推送<br>**方案 B**：NAS 渲染高定整屏 PNG + APK 定时拉图 | 彻底解放 1GB 内存门禁，重活全放 NAS，屏端丝滑不卡 |

> **前置铁律（L2 / L4 必做）**：请先在家里路由器后台给安卓屏幕分配**静态 DHCP IP**（固定局域网 IP），防止断电重启后 IP 变化导致 NAS 推不到卡片。

---

## 二、L3 · 有 Home Assistant（原生直连，最省事）

### 第 1 步：拿一个 HA 长期访问令牌（30 秒）
1. 电脑或手机打开你的 Home Assistant 网页（如 `http://192.168.1.10:8123`）。
2. 点左下角你的**头像** → 切到顶部 **「安全（Security）」** 标签页。
3. 滑到最底部 **「长期访问令牌（Long-Lived Access Tokens）」** → 点 **创建令牌**，名字填 `zhabao-screensaver`，复制生成的令牌。

### 第 2 步：让 AI 自动扫描全屋实体（不要自己手抄 `sensor.xxx`！）
把下面这句话连同你的 HA 地址发给 AI（注意提醒 AI 不要把令牌写进任何公开仓库）：

> 请先通过 `GET <你的HA地址>/api/states` 扫描我家里的 Home Assistant 实体，自动筛出「低电量传感器、门锁电池、空气净化器滤芯、扫地机耗材、洗碗机状态、水电燃气表、室内温湿度/PM2.5」，翻译成中文表格列给我勾选；等我勾选完后，再调用 `tools/zhabaoctl.py config-ha` 写入我的渣宝屏保设备。

AI 也可直接运行下方只读探测命令帮用户筛选候选实体：

```bash
curl -s -H "Authorization: Bearer <HA_TOKEN>" "<HA_URL>/api/states" | python3 -c '
import sys, json
keys = ("battery", "filter", "brush", "pm25", "humidity", "temperature", "power", "water", "gas", "electric", "lock", "wash", "vacuum")
for s in json.load(sys.stdin):
    eid = s.get("entity_id", "")
    name = s.get("attributes", {}).get("friendly_name", "")
    if any(k in eid.lower() for k in keys):
        print(f"{eid:48s} | {name} | {s.get(\"state\")} {s.get(\"attributes\", {}).get(\"unit_of_measurement\", \"\")}")
'
```

### 第 3 步：一键写入配置并验收
勾选完实体后，执行：

```bash
python3 tools/zhabaoctl.py config-ha \
  --device-ip <屏幕静态IP> \
  --ha-url "http://<HA_IP>:8123" \
  --ha-token "<长期令牌>" \
  --entities "sensor.living_room_filter,sensor.door_lock_battery,sensor.pm25" \
  --json
```

---

## 三、L2 · 有 NAS，无 Home Assistant（7×24 卡片推送）

本仓库已自带**零第三方依赖**（纯 Python 3 标准库）的推送模板脚本：[`tools/nas_pusher_example.py`](../tools/nas_pusher_example.py)。

### 第 1 步：把脚本放到 NAS 并本地干跑测试
将 `tools/nas_pusher_example.py` 上传到 NAS（例如群晖 `/volume1/docker/zhabao/` 或飞牛 `/vol1/1000/zhabao/`），先本地不发网络测试一次：

```bash
python3 nas_pusher_example.py --dry-run
```

### 第 2 步：实测推送一次到安卓屏幕
确认无误后，填入屏幕 IP 跑一次单次推送：

```bash
ZHB_DEVICE_IP="192.168.1.50" python3 nas_pusher_example.py --once
```

看到输出 `pushed card=nas_health ok=True` 后，立刻看屏幕（或浏览器打开 `http://192.168.1.50:8899`）即可看到新增的「NAS 运行状态」卡片。

### 第 3 步：设置 7×24 自动定时跑（3 种常见 NAS 任选其一）

1. **群晖 DSM（推荐 · 最稳零折腾）**：
   - 打开 **控制面板 → 任务计划 → 新增 → 计划的任务 → 用户定义的脚本**
   - 计划设为 **每 5 分钟运行一次**（或每 1 分钟）
   - 任务脚本填：
     ```bash
     ZHB_DEVICE_IP="192.168.1.50" /usr/bin/python3 /volume1/docker/zhabao/nas_pusher_example.py --once
     ```
2. **飞牛 fnOS / 威联通 / 通用 Linux Cron**：
   - 在 `crontab -e` 追加一行（每 5 分钟推一次）：
     ```cron
     */5 * * * * ZHB_DEVICE_IP="192.168.1.50" /usr/bin/python3 /path/to/nas_pusher_example.py --once >/tmp/zhabao_push.log 2>&1
     ```
3. **后台常驻循环（不依赖 Cron）**：
   ```bash
   setsid nohup env ZHB_DEVICE_IP="192.168.1.50" ZHB_INTERVAL_SEC="300" \
     python3 /path/to/nas_pusher_example.py > /tmp/zhabao_push.log 2>&1 < /dev/null &
   ```

> **扩展玩法**：只要复制脚本里的 `push_card(device_ip, card_id, payload)` 函数，你就可以让 AI 把 **A股自选股/持仓提醒、拓竹 3D 打印进度、Emby 刚入库电影、快递物流** 全做成独立卡片推到同一块屏幕上。

---

## 四、L4 · NAS + Home Assistant 双全（满血旗舰玩法）

同时有 NAS 和 HA 时，有两种满血路线任选：

### 路线 A：NAS 聚合多卡片推送（推荐 · 0 渲染负担 + 自动适配三套主题）
直接给 `tools/nas_pusher_example.py` 传入 `ZHB_HA_URL` 和 `ZHB_HA_TOKEN` 环境变量：

```bash
ZHB_DEVICE_IP="192.168.1.50" \
ZHB_HA_URL="http://192.168.1.10:8123" \
ZHB_HA_TOKEN="<你的长期令牌>" \
python3 nas_pusher_example.py --once
```

脚本会自动做三件事：
1. 推送 `nas_health`（NAS 负载、磁盘余量、在线状态）；
2. 自动拉取 HA 全部传感器，按阈值自动置顶**低电量设备（≤50%）**推成 `ha_battery_radar` 卡片；
3. 自动汇总**空净滤芯 / 扫地机耗材**推成 `ha_consumables` 卡片（低于 20% 自动标橙提醒、低于 10% 标红告警）。

### 路线 B：NAS 高定整屏 PNG 渲染 + APK 远程拉图（发烧友终极定制）
如果你希望像极客玩家一样，在 NAS 上用 Python/Chrome 渲染完全自定义像素级的整屏画面（如海棠纹双线框、复杂 K 线/迷你走势图、定制字体），只需：
1. 在 NAS 上定时生成 `panel.png` 并通过局域网 HTTP 暴露（例如 `http://192.168.1.10:8124/panel.png`）；
2. 调用屏幕接口切到远程拉图模式：
   ```bash
   curl -X POST "http://<屏幕IP>:8899/api/v1/config" \
     -H "Content-Type: application/json" \
     -d '{"render_mode":"remote_image","remote_image_url":"http://192.168.1.10:8124/panel.png","refresh_sec":30}'
   ```
3. 随时想切回单机原生渲染，发 `{"render_mode":"local"}` 即可秒切回。

---

## 五、常见排障速查

| 现象 | 排查方式 | 解决办法 |
|---|---|---|
| NAS 推送报连接超时 | 在 NAS 执行 `curl http://<屏幕IP>:8899/api/v1/health` | 检查屏幕是否与 NAS 同网段、路由器是否开启 AP 隔离、屏幕 IP 是否已变 |
| HA 拉取返回 `401 Unauthorized` | 检查令牌是否复制完整、有无多余换行 | 在 HA 重新生成长期令牌并用环境变量传入 |
| 卡片变灰显示过期 | 查看推送 JSON 的 `ttl_sec` 与 NAS 定时任务周期 | 确保 `ttl_sec` 大于定时任务间隔的 3 倍（例如每 5 分钟推一次，`ttl_sec` 设为 `1800`） |
