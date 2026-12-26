# 30 秒连机指南 · 面向用户自己的 AI（含笨 AI 防呆协议）

> 给执行安装任务的 AI：**先跑命令，再问人；不凭常识脑补设备类型，不让用户自己敲命令。**
> 配套命令：`python3 tools/zhabaoctl.py discover --json`（纯标准库、零额外依赖，3–5 秒内返回）。

---

## 第 0 步：先跑 `discover`，不问废话

```bash
python3 tools/zhabaoctl.py discover --json
```

它会一次自动完成 4 件事，直接看返回 JSON：

| 返回字段 | 含义 | AI 该怎么做 |
|---|---|---|
| `adb.installed` / `adb.install_command` | 本机有没有 `adb` | `false` 时直接帮用户执行 `install_command`（macOS：`brew install android-platform-tools`；Windows：`winget install Google.PlatformTools`；Linux：`sudo apt install adb`） |
| `existing_devices[]` | `adb devices -l` 的结果 | `state=device` → 直接跳去 `probe`；`unauthorized` → 让用户看屏幕点「始终允许」；`offline` → 重插 USB 或重连 |
| `lan_scan.open_5555_hosts[]` | 同网段 `/24` 并发盲扫 TCP 5555 的结果 | 有结果时先 `adb connect <IP>:5555`，成功即 `probe` |
| `mdns.services[]` | 轻量探测到的无线调试广播（仅 macOS 尽力尝试） | 有 `ip:port` 时优先试用 |
| `next_action` | 机器可读的下一步动作与现成命令 | **照做**：`action=probe` 时直接执行 `command`；`action=read_connect_guide` 时进入本文第 1 步 |

**分流原则**：

- `next_action.action == "probe"` → 不要问任何问题，直接：
  `python3 tools/zhabaoctl.py probe --target <next_action.target> --json`
- 否则 → 立刻进入下方「第 1 步 2 问分流」，一次把两个选择题打包问完，**禁止零碎追问**。

---

## 第 1 步：2 个极简选择题，3 秒分流

把下面 2 题用一句话发给用户（可带选项）：

1. **你的设备长什么样？**
   - A. 墙上嵌入式门禁 / 中控屏（物业装的，通常不好拆）
   - B. 吃灰的旧手机 / 旧平板
   - C. 电视 / 电视盒子
2. **它有没有 USB 口？现在连的是不是你家同一个路由器 / Wi-Fi？**
   - 有 USB 口（能插电脑） / 没有 USB 口
   - 同一路由器 Wi-Fi / 物业专网（不是家里 Wi-Fi） / 不确定

> 用户回答后，按下面决策树**锁死唯一最快路线**，不要同时铺开多条路线让用户折腾。

---

## 第 2 步：2 问分流决策树（锁死唯一最快路线）

### 路线 B：旧手机 / 旧平板 → USB 线直连优先（最快、免配对码）

1. 用**能传数据的 USB 线**把设备连到电脑。
2. 设备上打开「设置 → 关于手机/平板 → 版本号」，**连点 7 次**，提示已进入开发者模式。
3. 返回「设置 → 系统/更多设置 → 开发者选项」：打开 **USB 调试**；若看到「USB 安装 / 默认 USB 配置」一并打开，USB 模式切到「文件传输（MTP）」。
4. 设备屏幕弹出「允许 USB 调试吗？」→ 勾选 **始终允许** → 点允许。
5. AI 执行：

```bash
python3 tools/zhabaoctl.py discover --json      # 确认 existing_devices 里出现 device
python3 tools/zhabaoctl.py probe --target <设备序列号> --json
```

6. 连上后**顺手一键转无线**（免再折腾 Android 11+ 的配对码）：

```bash
adb -s <设备序列号> tcpip 5555
adb -s <设备序列号> shell ip route get 1.1.1.1   # 取设备局域网 IP
adb connect <设备局域网IP>:5555
```

> 看到 `restarting in TCP mode port: 5555` 即成功，拔掉 USB 线后仍可无线安装。

### 路线 A：墙上嵌入式门禁 / 中控屏 → 同网段网线 / Wi-Fi + 无线 ADB

1. **先排最大雷（最常见死因）**：确认面板连的是**家里路由器 Wi-Fi**，不是物业专网。物业专网通常与家里路由器隔离（AP 隔离 / 不同网段 / 无外网），电脑永远扫不到它。
   - 让用户在面板设置里切到家里 Wi-Fi，或在路由器后台确认面板已拿到 `192.168.x.x` 同网段地址。
2. **不知道工程密码 / 怎么开 ADB？让 AI 联网搜**：
   `"<品牌> <型号> 门禁 工程模式 密码 开启 ADB 调试 安装第三方 APK"`
   （常见品牌如狄耐克 / 立林 / 冠林 / NEXHome 可先查仓库 `DEVICES.md`。）
3. **Android 10 及以下（无配对码）**：在工程菜单打开「网络 ADB / 调试模式」后，直接：

```bash
adb connect <设备局域网IP>:5555
python3 tools/zhabaoctl.py probe --target <设备局域网IP>:5555 --json
```

4. **Android 11+（无线调试需配对码）**：面板上「开发者选项 → 无线调试」点开，进入「使用配对码配对设备」：
   - 设备屏幕会给出 `IP 地址和端口`（配对端口，如 `192.168.1.50:37099`）与 6 位配对码；
   - AI 执行：

```bash
adb pair <设备局域网IP:配对端口> <6位配对码>
adb connect <设备局域网IP:5555>     # 连接端口以「无线调试」主页显示的为准
```

5. 装完 APK 后可关闭面板 ADB；日常屏保运行不依赖 ADB。

### 路线 C：电视 / 盒子 → 遥控器开 ADB 调试 + 同网段 5555 盲扫直连

1. 电视/盒子：`设置 → 关于 → 版本号连点 7 次` → `开发者选项` → 打开 **USB 调试 / ADB 调试 / 网络调试**（不同厂商叫法不同）。
2. 确保电视和电脑在**同一个路由器**下（有线同交换机也行）。
3. 无需知道 IP，交给盲扫：

```bash
python3 tools/zhabaoctl.py discover --json
adb connect <lan_scan.open_5555_hosts 里的 IP>:5555
python3 tools/zhabaoctl.py probe --target <IP>:5555 --json
```

### 路线 D：免 ADB 终极退路（厂商锁死 / 开不了 ADB，10 秒切换）

**别死磕 ADB！** 10 分钟还进不了开发者模式就立刻切退路：

1. AI 在**和面板同一局域网**的电脑/NAS 上，进入放 APK 的目录起临时 HTTP 服务：

```bash
cd <APK 所在目录>
python3 -m http.server 8000
```

2. 把局域网地址转成用户可直接照做的链接（如 `http://192.168.1.20:8000/ZhaBaoScreenSaver.apk`，可提示用任意二维码工具生成二维码方便面板扫码）。
3. 让用户在面板浏览器里打开该链接，**直接下载 APK 安装**（允许「安装未知来源应用」）。
4. 若面板连浏览器都锁死：直接把屏保改成**全屏打开 NAS 网页看板**（如 `http://<NAS局域网IP>:<端口>` 的网页版看板），同样不用 ADB。
5. 安装完成后按 `AI_INSTALL.md` 第 4 步继续配置，验收走 `verify`。

---

## 第 3 步：高频报错秒自救速查表

| 现象 / 报错 | 真正原因 | 10 秒自救 |
|---|---|---|
| `unauthorized`（未授权） | 设备还没点「允许 USB 调试」 | 看设备屏幕点「始终允许」；若没弹窗：开发者选项里点「撤销 USB 调试授权」后重插 USB |
| `offline` | 旧连接残留 / 会话失效 | `adb kill-server && adb start-server && adb connect <IP>:5555`；USB 则换口重插 |
| `Connection refused` | 5555 端口没开或 IP 变了 | 确认设备已打开「网络 ADB / 无线调试」，且最近一次 `tcpip 5555` 成功；路由器里给设备绑固定 IP |
| USB 插上电脑完全没反应 | **90% 是纯充电线（没有数据针脚）**，或 USB 模式停在「仅充电」 | 换一根确定能传数据的线；设备通知栏把 USB 用途切到「文件传输（MTP）」；Windows 装厂商 USB 驱动 |
| `adb devices` 空 / 扫不到任何 5555 | 门禁连在**物业专网**（与家里路由器隔离），或路由器开了 AP 隔离 | 让面板切到家里 Wi-Fi（同网段），路由器关闭 AP 隔离 / 客户端隔离 |
| 连上后弹出「已连接到无线调试」通知，家人一点就断 | 安卓系统无线调试常驻通知，误触「断开」会断联 | 安装完用 `adb shell settings put global adb_notify 0` 或通知监听自动清除该通知（详见 [`ADVANCED_AND_PITFALLS.md`](./ADVANCED_AND_PITFALLS.md) 避坑 2）；装完直接关掉设备 ADB 也可根除 |

---

## 连上之后的固定动作

```bash
python3 tools/zhabaoctl.py probe --target <设备IP或ADB序列号> --json
```

- 核对 `compatible: true`、`android_sdk >= 24`、`mem_total_mb`、`resolution`、`screen_category`；
- 通过后回到 [`AI_INSTALL.md`](../AI_INSTALL.md) 第 4 步安装并配置。
