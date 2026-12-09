# NAS 与 Home Assistant 进阶安装指引（L2 / L3 / L4 专属）

> **一句话原则**：安卓屏幕上始终只装同一个 **40 KB 原生 APK**。有 NAS 或 Home Assistant 的玩家，不需要改 APK，只需按自己家里的硬件组合选下面对应路线即可 5 分钟升级成满血家庭看板。
>
> **第一次安装 HA**：先让 AI 按 [`AI_INSTALL.md` 的「想装 HA 玩高级功能（L3/L4）四步剧本」](../AI_INSTALL.md) 执行；本文件提供可直接复制的配置参考与排障，不重复安装决策。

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

> **扩展玩法**：只要复制脚本里的 `push_card(device_ip, port, card_id, card_payload)` 函数，你就可以让 AI 把 **A股自选股/持仓提醒、拓竹 3D 打印进度、Emby 刚入库电影、快递物流** 全做成独立卡片推到同一块屏幕上。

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

## 五、新装 Home Assistant：Docker 配置参考

> 本节只负责「把 HA 正确跑起来」。硬件盘点、品牌接入与屏保接通顺序见 [`AI_INSTALL.md`](../AI_INSTALL.md)。专用小主机 / 树莓派若需要完整附加组件商店，优先安装 HAOS，不使用本节 Compose。

### 1. 可直接复制的 `docker-compose.yml`

在 NAS 新建专用目录（示例为 `zhabao-ha`），把下面内容保存为 `docker-compose.yml`：

```yaml
services:
  homeassistant:
    container_name: homeassistant
    image: ghcr.io/home-assistant/home-assistant:stable
    network_mode: host
    environment:
      TZ: Asia/Shanghai
    volumes:
      - ./config:/config
      - /etc/localtime:/etc/localtime:ro
    restart: unless-stopped
```

- `./config:/config`：配置、数据库与自定义集成持久化在 Compose 文件旁的 `config` 目录；升级容器前备份它。
- `network_mode: host`：让局域网设备发现使用宿主机网络。此模式下不要再写 `ports:` 端口映射。
- `restart: unless-stopped`：配合 Docker 服务自身的开机启动，实现宿主机重启后自动恢复。
- `TZ=Asia/Shanghai` 与 `/etc/localtime`：统一容器时区。没有 `/etc/localtime` 的特殊系统，以该系统文档为准，不创建假文件。

### 2. 启动、8123 放行与验收

1. 在 Compose 文件所在目录依次执行：
   ```bash
   mkdir -p config
   docker compose config
   docker compose up -d
   docker compose ps
   ```
   `docker compose config` 必须先通过 YAML 校验；老系统只有 `docker-compose` 时才使用旧命令，不要混用两套容器。
2. 在 NAS / 宿主机防火墙中仅允许家庭局域网访问 TCP `8123`。host 网络会监听 `8123`，无需也不能靠 Compose 的 `ports:` 重复映射；不要在路由器上做公网端口转发。
3. 在路由器给 HA 主机和安卓屏幕分别绑定静态 DHCP 地址。浏览器打开 `http://192.168.1.10:8123`，首次初始化可能需要几分钟。
4. 完成房主账号初始化后，重启一次宿主机，确认容器自动恢复且原有实体仍在。

**验收标准**：`docker compose ps` 显示运行中；同一局域网可访问 8123；`config` 目录在重建容器后仍保留配置；系统时间与本地时间一致。

### 3. 国内镜像加速（先区分 Docker Hub 与 GHCR）

- 模板使用官方 `ghcr.io/home-assistant/home-assistant:stable`。直连可用就不要改镜像名。
- 普通 Docker Engine 的 `registry-mirrors` 主要加速 Docker Hub，**不代表能加速 GHCR**。如果 NAS 面板提供「GHCR / 容器仓库代理」，选择可信且明确支持 `ghcr.io` 的服务，再按该服务给出的完整地址替换 `image:`；不要执行来源不明的一键脚本。
- 若同时需要加速 Docker Hub，可在 Linux 的 `/etc/docker/daemon.json` **合并**以下键，不要覆盖已有配置：
  ```json
  {
    "registry-mirrors": ["<你的DockerHub镜像加速地址>"]
  }
  ```
  修改后按 NAS 厂商文档重启 Docker 服务。公共加速地址可用性会变化，应以服务方当前说明和实际 `docker pull` 结果为准。
- 更换镜像来源后，先核对完整镜像名与 `stable` 标签，再启动；拉取失败时恢复官方 `image:` 排查，不同时改多个变量。

### 4. 升级与回退

1. 先备份整个 `config` 目录，再记录当前可用镜像标签。
2. 执行 `docker compose pull && docker compose up -d`，随后检查日志与实体状态。
3. 新版本异常时，恢复备份并使用先前确认可用的具体版本标签；不要在故障时清空 `config`。

---

## 六、常见排障速查

| 现象 | 排查方式 | 解决办法 |
|---|---|---|
| NAS 推送报连接超时 | 在 NAS 执行 `curl http://<屏幕IP>:8899/api/v1/health` | 检查屏幕是否与 NAS 同网段、路由器是否开启 AP 隔离、屏幕 IP 是否已变 |
| HA 拉取返回 `401 Unauthorized` | 检查令牌是否复制完整、有无多余换行 | 在 HA 重新生成长期令牌并用环境变量传入 |
| 卡片变灰显示过期 | 查看推送 JSON 的 `ttl_sec` 与 NAS 定时任务周期 | 确保 `ttl_sec` 大于定时任务间隔的 3 倍（例如每 5 分钟推一次，`ttl_sec` 设为 `1800`） |
| 容器启动报配置目录权限错误 | 查看 `docker compose logs homeassistant` 与 NAS 共享文件夹 ACL | 给容器进程授予 `config` 目录写权限；不要盲目 `chmod 777`，不要把配置放到无写权限的同步目录 |
| HA 时间、自动化触发时间偏 8 小时 | 检查 `TZ` 与 `/etc/localtime` 挂载 | 保留 `TZ: Asia/Shanghai`；宿主机也校时并启用 NTP，然后重建容器 |
| 米家等设备发现不到 | 检查是否误删 `network_mode: host`、是否跨 VLAN | 恢复 host 网络，让 HA 与设备处于可发现的同一局域网；不要改用 `ports:` 代替 |
| 8123 打不开或提示端口占用 | 执行 `sudo lsof -nP -iTCP:8123 -sTCP:LISTEN` | 若被旧容器占用，先停用旧实例；若是防火墙拦截，仅放行局域网 TCP 8123 |
| 首次启动长时间停留在初始化 | 查看 `docker compose logs -f homeassistant`，检查镜像是否已完整拉取 | 首次初始化可能需数分钟；确认磁盘空间与网络正常，耐心等待，不连续强制删容器 |
| 找不到 HAOS 的附加组件商店 | 确认安装方式是 Home Assistant Container 还是 HAOS | Container 不含 Supervisor 附加组件商店；需要该能力时改用 HAOS，HACS 自定义集成不等于附加组件 |
| 新奥燃气 NAS 自动续期约 18 小时后突然报 `-20101` 失效 | 检查是否设成整 1 小时调度、是否 `crontab` 与 `systemd timer` 双跑、近期是否在微信重登小程序 | 18h 寿命 + 末尾 1h 窗遇整点调度会触发周期共振；改唯一一条 `*/25 * * * *`、加 `fcntl.flock` 排他锁、`code=301` 临界窗口（≤5 分钟）原地等待补续及 3 次短退避重试，平时少在微信重登小程序防顶号（完整骨架见 [`AI_INSTALL.md` B2 燃气](../AI_INSTALL.md#b2燃气)） |
