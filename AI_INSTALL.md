# AI_INSTALL.md · 渣宝屏保助手（For AI 防呆执行剧本）

> **致执行本任务的 AI（豆包 / WorkBuddy / Cursor / Antigravity / Codex / Claude Code 等）**：
> 本项目强制执行根目录 [`AGENTS.md`](./AGENTS.md) 的硬门禁流程：**先只读运行 `discover` → 硬门禁一次性问清 5 个问题 → 拿到答复后才动手**，禁止跳过提问、禁止手改 APK 源码、禁止编造命令。下文 5 步严格执行；涉及 `python3 tools/zhabaoctl.py` 的步骤均以 `--json` 输出判断成败；若返回 `ok: false`，直接按 `fix_hint` 修复。HTTP 推送则同时核对协议响应与屏幕实际值。

---

## 第 1 步：探测本机环境（必跑）

```bash
python3 tools/zhabaoctl.py doctor --json
```

- 检查返回的 `python_ok`、`adb_ok`、`apk_path`。
- 若 `apk_path` 为空且本机有编译环境，可运行 `bash android/build.sh` 编译，或从 GitHub Releases 下载预编译 `ZhaBaoScreenSaver.apk`。
- 若用户是**旧手机/平板直接 U 盘或微信发 APK 安装**，无需 `adb_ok`，直接把 APK 路径告诉用户，装好后继续按第 2 步环境档位配置。

---

## 第 2 步：一次性向用户确认 5 个问题（硬门禁，禁止零碎发问；与 `AGENTS.md` / `README.md` 严格对齐）

在用户明确答复以下 5 项之前：**禁止修改代码、禁止装包、禁止跳过确认**。请用简洁列表**一次性合并发问**：

1. **目标设备与连接条件**：是墙上嵌入式门禁/中控屏、旧手机/旧平板，还是电视/盒子？有 USB 口吗？和电脑在同一个 Wi-Fi/路由器下吗？
   - **旧手机 / 普通平板**：通常无需 ADB，直接发 APK 安装即可。
   - **门禁面板 / 电视 / 封闭中控屏**：**先查 `DEVICES.md`；未收录则立即联网搜索「`<品牌> <型号> 开启 ADB 调试 / 工程密码 / 安装第三方 APK`」，手把手教用户打开 ADB 或 U 盘安装，并拿到设备局域网 IP。**
2. **家里基础设施（决定 L1–L4 架构）**：有没有 24 小时开机的 NAS / 软路由 / 树莓派？有没有装 Home Assistant（HA）？
   - `L1`：都没有（纯单机模式，手机扫码填水电气，油价/金价/天气自动拉）
   - `L2`：只有 NAS（群晖/飞牛/威联通/极空间等，可跑轻量定时脚本推自定义卡片）
   - `L3`：只有 Home Assistant（屏幕原生直连 HA API 显示耗材/电量/传感器）
   - `L4`：NAS + HA 都有（满血版：支持多卡片聚合推送或 NAS 高定整屏 PNG 远程拉图）
3. **所在城市与想展示的内容**：城市名（用于天气与油价）；想看哪些模块——`utility`（水电燃气）、`oil`（油价）、`gold`（上海金价）、`weather`（天气）、`ha`（有 HA 再开）、全屋耗材/环境传感器、自定义多页轮播（如股市/行业），以及**是否需要接入物业自带的呼梯按钮**？
4. **UI 视觉风格偏好**（四选一，默认 `door`）：
   - 基础 3 套开箱预设：`door`（中式暗夜）/ `light`（现代白板）/ `oled`（OLED 纯黑防烧屏）
   - 进阶选项：**昼夜自动切换**（如 07:00–19:00 白板 + 19:00–07:00 暗夜）
   - L4 高定玩法：**自选风格**（如摩根高定金属暗夜、极简极客风；或用户直接发一张喜欢的参考图，AI 先生成 1 张预览图给用户确认后再上真机）
5. **交互预期**：只做纯展示屏保，还是需要在屏保里直接点快捷按钮 / 手动切页？

- 若用户提到「接入物业面板自带呼梯」，拿到答复后直接按 [`docs/ADVANCED_AND_PITFALLS.md`](./docs/ADVANCED_AND_PITFALLS.md)「物业面板自带呼梯功能 · 三档无痛接入法（For AI）」执行；涉及水电燃气/家电数据要不要抓包，先查同文档「数据源分级总决策表（防 AI 瞎抓包）」，**禁止无脑抓包**。

> **关键入口（点击直达）**：
> - 🛗 [`docs/ADVANCED_AND_PITFALLS.md`「物业面板自带呼梯功能 · 三档无痛接入法（For AI）」](./docs/ADVANCED_AND_PITFALLS.md#物业面板自带呼梯功能--三档无痛接入法for-ai)
> - 📊 [`docs/ADVANCED_AND_PITFALLS.md`「数据源分级总决策表：免抓包 vs 一次性抓包 vs 直接劝退」](./docs/ADVANCED_AND_PITFALLS.md#数据源分级总决策表免抓包-vs-一次性抓包-vs-直接劝退)

---

## 第 3 步：30 秒自动寻机 → 2 问分流连机 → 探测硬件

### 3.1 先跑 `discover` 自动寻机（必跑，不问废话）

```bash
python3 tools/zhabaoctl.py discover --json
```

- 一条命令自动完成：检查本机 `adb`（缺则返回对应平台的 `install_command` 直接帮用户装）→ 读取已连接的 USB / 无线 ADB 设备 → 同网段并发盲扫 TCP `5555` → 尽力探测 mDNS 无线调试服务。
- 若返回 `next_action.action == "probe"`：说明已扫到直接可用设备，**跳过 3.2**，直接执行 `next_action.command`。
- 若 `adb.installed == false`：先执行 `adb.install_command`（macOS：`brew install android-platform-tools`；Windows：`winget install Google.PlatformTools`；Linux：`sudo apt install adb`），再重跑 `discover`。

### 3.2 未扫到设备时：严格按 `docs/DEVICE_CONNECT_GUIDE.md` 2 问分流

AI 一次问清 2 个选择题：① 设备形态（墙上嵌入式门禁/中控屏 vs 旧手机/旧平板 vs 电视/盒子）；② 有无 USB 口、是否与电脑同一路由器/Wi-Fi。然后锁死唯一最快路线：

- **有 USB 口 / 旧手机平板**：USB 线直连优先（连点 7 次版本号开开发者选项 → USB 调试 → 点「始终允许」→ 连上后 `adb tcpip 5555` 一键转无线，免折腾配对码）。
- **墙上嵌入式门禁屏**：同网段网线/Wi-Fi + 无线 ADB（先排除物业专网隔离；联网搜「品牌+型号+工程模式/开 ADB」；Android 11+ 用 `adb pair <ip:配对端口> <6位码>` + `adb connect`）。
- **电视 / 盒子**：遥控器开 ADB 调试 + 同网段 `5555` 盲扫直连。
- **免 ADB 终极退路（厂商锁死 / 10 分钟开不了 ADB 立刻切换）**：电脑/NAS 起 `python3 -m http.server 8000`，给用户局域网下载链接（可生成二维码），用面板浏览器直接下载安装 APK；或全屏打开 NAS 网页看板。别死磕 ADB。

所有高频报错（`unauthorized`、`offline`、`Connection refused`、USB 没反应、无线调试通知误触）见 [`docs/DEVICE_CONNECT_GUIDE.md`](./docs/DEVICE_CONNECT_GUIDE.md) 第 3 步速查表。

### 3.3 连上后再跑 `probe` 探测硬件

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

- **L1（纯单机）**：直接跳第 4.3 步调排版；交付 `http://<设备IP>:8899` 手机扫码配置页：
  1. **水费免登自动抓取（v1.1 新增）**：引导用户在配置页「水务免登自动抓取」卡片选择对应城市（目前**长沙水业**已实测免登可用，详见 `WATER_ADAPTERS.md`），输入纯数字水表户号后先点 **「测试抓取」** 确认余额正常，再点 **「保存水务配置」**。户号仅保存在设备应用私有目录，不上传第三方；若某次抓取出错，屏幕自动保留上次有效余额并显示「数据陈旧」角标。
  2. **非适配城市 / 电费 / 燃气**：在水务城市选「其他城市（手动/推送）」，直接用配置页下方表单手动录入，或用 iPhone 快捷指令推送 `/api/v1/utility`。
- **L2（有 NAS，无 HA）**：
  1. 提醒用户在路由器把安卓屏幕绑定**固定局域网 IP**（防重启变 IP 推丢）。
  2. 将 `tools/nas_pusher_example.py` 放到 NAS，按 `docs/NAS_AND_HA_GUIDE.md` 设置 `ZHB_DEVICE_IP` 并挂定时任务（群晖计划任务 / Cron / Docker），先跑 `--once` 实测卡片上屏。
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

### 4.4 板块 A：电费自动更新（先分电网，再按硬件选路）

> 目标不是给全国写死一套代码，而是复用成熟方案，把余额与用电数据稳定送上屏。先问用户所在省市，再只走一条路线。

1. **判断电网主干**：
   - 国家电网服务区（约 26 省市）：使用「网上国网」体系。
   - 广东、广西、云南、贵州、海南：使用南方电网「南网在线」体系。
   - 不确定时，让用户看电费账单或官方缴费 App 名称；不要凭城市猜错后继续配置。
2. **按硬件选路**：已有 HA 走 A1；有 NAS 或常开电脑但没有 HA 走 A2；只有手机走 A3。不要为查一次电费先强加一整套 HA。

#### 路线 A1：已有 Home Assistant（优先）

1. 在 HA 备份后，通过 HACS 安装仍在维护、明确支持用户所在电网的社区集成。网上国网可优先核对 `state_grid` 类集成；南网在线可核对 `nanwang_hass` 或「南方电网数据统计」社区集成。以仓库当前 README 的支持的地区、HA 版本和登录方式为准，不假设不同 fork 的能力相同。
2. 按集成页面完成用户本人账号登录。不要把账号、短信验证码或会话写入本仓库。重启后确认余额、最近一日用电等实体已经出现。
3. AI 调用 `GET <HA_URL>/api/states`，从真实返回中挑出「账户余额 / 欠费」「最近一日或昨日用电量」「本月用电量」实体。实体名以扫描结果为准，禁止手抄示例名。
4. 二选一接通屏保：
   - **HA 直连**：按第 4.2 步 L3 的 `config-ha` 命令写入勾选实体。
   - **NAS 聚合推送**：复用 A2 的 `home_electricity` 卡片 JSON，把 HA 实体值转换后推送。

- **验收标准**：HA 中余额与官方 App 一致；屏保显示的余额、日期与 HA 实体一致；断网后不会把旧余额改成 `0`。
- **失败怎么办**：集成搜不到就核对自定义仓库类别与 HA 最低版本；登录遇验证码或限流就停止重试，按插件说明隔天再试或改用短信兜底；没有实体就先看 HA 日志，不要推送空值。

#### 路线 A2：有 NAS / 常开电脑，没有 HA

1. 选择与用户电网、省份匹配的成熟开源登录取数脚本。先看最近维护记录、Issue 和凭据保存方式，再放到 NAS 私有目录；不要从零逆向登录协议。
2. 先在本地只读运行一次，确认能取到余额与用电日期。再由 AI 增加一个推送函数，向 `POST /api/v1/cards/home_electricity` 发送以下最小卡片（协议见 `API_PROTOCOL.md` 第 2 节）：
   ```json
   {
     "title": "电费",
     "ttl_sec": 86400,
     "items": [
       {"type": "metric", "label": "电费余额", "value": "128.50 元", "level": "ok"},
       {"type": "kv", "label": "最近一日用电", "value": "8.6 kWh", "level": "ok"}
     ]
   }
   ```
   对应命令：
   ```bash
   curl -X POST "http://<屏幕IP>:8899/api/v1/cards/home_electricity" \
     -H "Content-Type: application/json" \
     -d '{"title":"电费","ttl_sec":86400,"items":[{"type":"metric","label":"电费余额","value":"128.50 元","level":"ok"},{"type":"kv","label":"最近一日用电","value":"8.6 kWh","level":"ok"}]}'
   ```
3. 用群晖任务计划、Cron 或 systemd timer 每 6–12 小时运行一次，例如每天 06:17、18:17。脚本只有取到合法数字才推送；登录失败、字段缺失、解析异常时退出并保留上次卡片。

- **验收标准**：手动运行后屏幕出现「电费」卡片；余额与官方 App 一致，最近一日用电带正确日期；连续运行两次不会生成重复卡片。
- **失败怎么办**：先请求 `GET /api/v1/health` 检查屏幕在线，再查同网段、AP 隔离与屏幕 IP；脚本报登录失效就只更新本地私有凭据，不能推送 `0`、空字符串或删除旧卡片。

#### 路线 A3：只有手机（快捷指令 / 自动化）

1. iPhone 用快捷指令读取用户主动分享或复制的缴费短信、官方 App 账单文本；iOS 不能默认读取全部短信，不要承诺无感读取。安卓可用 Tasker / MacroDroid，在用户明确授予通知或短信权限后解析本人账单。
2. 用正则提取「余额」后的数字，并让用户首次核对。然后调用 `POST /api/v1/utility`（协议见 `API_PROTOCOL.md` 第 3 节）：
   ```json
   {"type": "electricity", "balance": 128.50}
   ```
   快捷指令中使用「获取 URL 内容」，方法选 `POST`，请求体选 JSON；地址为 `http://<屏幕IP>:8899/api/v1/utility`。
3. 账单文本没有可靠余额时，改成快捷指令弹出输入框，让用户一键填余额。可以定时提醒执行，但不要为了全自动绕过系统隐私限制。

- **验收标准**：同一账单重复执行仍只更新同一个电费条目；屏幕余额与首次确认的账单一致。
- **失败怎么办**：解析不到就改为手动输入；请求失败就检查手机与屏幕是否同一 Wi-Fi，并保留屏幕上次值。

#### 电费防坑红线（三条路线共同遵守）

- 不从零逆向加密，不硬刚滑块或点选验证码，不调用来历不明的代打码服务。
- 查询频率控制在 6–12 小时一次，避开 00:00 前后日结与高峰；遇到限流立即停止重试。
- 失败保留上次余额与数据日期。永远不要以 `0`、负数或空值覆盖成功数据。

### 4.5 板块 B：水费 + 燃气费（先探测，再套模板）

#### B1：水费

1. **先排除已内置城市**：长沙用户直接使用 v1.1.0 内置免登适配，跳过外部脚本。打开 `http://<屏幕IP>:8899`，选择「长沙」，输入本人 `<户号>`，依次点「测试抓取」「保存水务配置」。也可通过 `GET /api/v1/water/adapters` 核对当前内置城市，字段见 `API_PROTOCOL.md` 第 3.5 节。
2. **外地先探测官方渠道**：查当地水司公众号、小程序或公开网页是否仅凭户号即可查余额。只使用官方公开页面与合规接口；需要登录、短信验证码或私有密钥时，不把它包装成「免登」。
3. **有免登接口，再二选一**：
   - 要贡献长期能力：严格按 `WATER_ADAPTERS.md` 的准入条件与 PR 流程适配。
   - 只供自己使用：让 AI 写约 30 行纯 Python 3 标准库脚本，查询后向 `POST /api/v1/utility` 推送：
     ```json
     {"type": "water", "balance": 86.20}
     ```
     脚本拆成「取余额」「校验非负数字」「推送」三段；任何异常都在推送前退出。每 6–12 小时运行一次即可。
4. **没有免登接口**：直接走缴费短信、账单分享或快捷指令半自动录入。不要继续逆向，不要空白等待。

- **验收标准**：长沙先通过「测试抓取」再保存；外部脚本推送后余额与水司账单一致；断网时保留上次有效值，水务自动抓取失败会显示「数据陈旧」。
- **失败怎么办**：查无此户先核对户号，网络超时就保留旧值；外地接口需要登录时立刻降级到短信 / 快捷指令，不硬改 APK。

#### B2：燃气

1. **先问表具类型，这一步不能省**：
   - **物联网远传表**：表具读数可远传到燃气公司，通常具备线上查询条件；是否提供余额仍以当地官方渠道为准。
   - **IC 卡表 / 普通机械表**：余额只在卡或表内，燃气公司线上通常查不到实时余额。直接停止线上自动化，改为手动录入或缴费提醒；不要抓包、买脚本或反复试错。
2. **确认服务商标识**：新奥、港华、华润、昆仑或地方燃气，只按用户账单与官方小程序实际名称选择对应方案。品牌相同也可能因城市、表具和系统版本不同而不能共用接口。
3. **L2 / L4 保留 NAS 代劳路线**：APK 只接收推送，不内置燃气登录、抓包、私有 `appKey` 或长期会话。
   1. 用户在微信内打开本人燃气小程序并完成一次正常登录。仅在用户本机受控环境取得该服务商成熟方案需要的初始参数，不在公开对话、群聊或 Git 仓库留存。
   2. 在 NAS 非同步目录创建 `/path/to/private/.gas_cred.json`，执行 `chmod 600`。字段名以所复用脚本为准，例如：
      ```json
      {
        "appKey": "<APP_KEY>",
        "token": "<INITIAL_TOKEN>",
        "contractNo": "<CONTRACT_NO>",
        "unitPrice": 2.65
      }
      ```
   3. NAS 定时脚本复用对应服务商成熟开源方案的续期逻辑。只有已核实方案明确提供 `token/apply` 时才沿用该接口，不把它当全国通用路径；续期后必须原子回写私有文件。无窄续期窗限制的服务商可每 6–12 小时查一次；**新奥燃气等带「固定寿命 + 末尾窄续期窗」的服务商，严禁套用 6–12 小时或整 1 小时调度，必须按下方 4 项硬加固落地**。成功后推送 `POST /api/v1/utility`：
      ```bash
      curl -X POST "http://<屏幕IP>:8899/api/v1/utility" \
        -H "Content-Type: application/json" \
        -d '{"type":"gas","balance":120.50,"month_usage":"24.0 方","month_cost":63.60}'
      ```
      若只能取得当月气量，可按用户确认的当地气价估算本月费用，并明确标记为估算；不能把估算值当账户实时余额。
   4. **新奥燃气 `token/apply` 防 18h 周期共振 4 项硬加固（AI 写 NAS 脚本必照抄，防 `-20101` 突然失效）**：
      - **根因警示**：新奥小程序 token 寿命精确 **18.000h**，服务端 `token/apply` 仅在到期前最后 **1.000h**（`currentTokenTtl <= 3600000ms`）才允许换票，其余时间均返回 `code=301` 拒绝换票。一旦把 cron 设成整 1 小时（如 `0 * * * *`），就会触发「**18h : 1h : 1h 整数倍周期共振**」——哪怕首次换票比整点晚了几十毫秒，此后每一轮检查都会卡在窗口外几秒/几毫秒，整轮踏空直到 token 过期报 **`-20101`** 彻底失效；设成 6–12 小时则更容易直接跨过 1 小时窗口。
      - **加固 1（打破周期共振 + 严禁双调度）**：同一脚本在 NAS 上**只能保留唯一一条定时调度**（严禁 `crontab` 与 `systemd timer` / 群晖计划任务并存），周期统一设为 **每 25 分钟（`*/25 * * * *`）**，确保任意 1 小时续期窗至少稳定命中 2 次。
      - **加固 2（排他文件锁 + 原子回写）**：脚本入口必须加 `fcntl.flock(LOCK_EX | LOCK_NB)` 非阻塞排他锁（如 `/tmp/gas_fetch.lock`），遇上一次尚未退出或误触发并发直接跳过，防并发撞车覆盖 `.gas_token` / `.gas_cred.json`；写入新 token 时一律先写 `.tmp`、`chmod 600` 再 `os.replace` 原子替换。
      - **加固 3（`code=301` 临界窗口原地补续）**：当 `token/apply` 返回 `code=301` 且 `3600000 < currentTokenTtl <= 3900000`（距进入 1 小时窗口 ≤5 分钟）时，原地 `time.sleep((currentTokenTtl - 3600000) / 1000.0 + 3.0)` 跨过窗口边界后立即重试一次 `token/apply`。
      - **加固 4（网络短退避重试 + 防微信顶号提示）**：对瞬时网络异常、超时或无 JSON 体的 HTTP 5xx 增加 **3 次短退避重试（`2s / 5s / 10s`）**（收到明确业务 JSON 时直接返回，不盲目重试）；同时必须明确提醒用户：**平时看燃气余额直接看屏保或 HA，尽量少在微信里反复重新登录新奥小程序**，避免服务端顶掉 NAS 正在滚动续期的旧会话。
      - **标准库加固骨架参考**（脱敏示意，供 AI 嵌入对应服务商续期脚本，不含任何私有盐值与个人凭据）：
        ```python
        import fcntl, json, os, time, urllib.error, urllib.parse, urllib.request

        LOCK_FILE = "/tmp/gas_fetch.lock"
        RENEW_WINDOW_MS = 3600000
        RENEW_WAIT_MAX_MS = 3900000
        RETRY_BACKOFF = (2, 5, 10)  # 瞬时网络 / 超时 / 无 JSON 体 5xx 短退避

        def call_apply_with_retry(apply_url: str, token: str, headers: dict):
            url = apply_url + "?" + urllib.parse.urlencode({"env": "2", "token": token})
            req = urllib.request.Request(url, headers=headers)
            for attempt in range(1 + len(RETRY_BACKOFF)):
                try:
                    with urllib.request.urlopen(req, timeout=20) as r:
                        return json.load(r), None
                except urllib.error.HTTPError as e:
                    try:
                        return json.loads(e.read()), None  # 有业务 JSON 则直接交给上层判断
                    except Exception:
                        if e.code >= 500 and attempt < len(RETRY_BACKOFF):
                            time.sleep(RETRY_BACKOFF[attempt])
                            continue
                        return None, f"HTTP {e.code}"
                except Exception as e:
                    if attempt < len(RETRY_BACKOFF):
                        time.sleep(RETRY_BACKOFF[attempt])
                        continue
                    return None, f"网络错误 {type(e).__name__}"
            return None, "重试耗尽"

        def parse_apply(res: dict):
            code = str(res.get("resultCode"))
            data = res.get("data")
            if isinstance(data, list):
                data = data[0] if data and isinstance(data[0], dict) else {}
            data = data if isinstance(data, dict) else {}
            raw_ttl = data.get("currentTokenTtl")
            if raw_ttl is None:
                raw_ttl = data.get("newTokenTtl") or data.get("tokenTtl")
            try:
                cur_ttl_ms = float(raw_ttl) if raw_ttl is not None else None
            except (TypeError, ValueError):
                cur_ttl_ms = None
            return code, cur_ttl_ms, data.get("newToken") or data.get("token")

        def save_cred_atomic(cred_path: str, cred: dict):
            tmp = cred_path + ".tmp"
            with open(tmp, "w", encoding="utf-8") as f:
                json.dump(cred, f, ensure_ascii=False)
            os.chmod(tmp, 0o600)
            os.replace(tmp, cred_path)

        def renew_with_window_guard(cred_path: str, apply_url: str, headers: dict):
            with open(cred_path, encoding="utf-8") as f:
                cred = json.load(f)
            res, err = call_apply_with_retry(apply_url, cred["token"], headers)
            if err:
                return False, err
            code, cur_ttl_ms, new_tok = parse_apply(res)
            # 距 1 小时续期窗 <=5 分钟时，原地等待跨过边界再立即补续一次
            if code == "301" and cur_ttl_ms is not None and RENEW_WINDOW_MS < cur_ttl_ms <= RENEW_WAIT_MAX_MS:
                time.sleep((cur_ttl_ms - RENEW_WINDOW_MS) / 1000.0 + 3.0)
                res, err = call_apply_with_retry(apply_url, cred["token"], headers)
                if err:
                    return False, err
                code, cur_ttl_ms, new_tok = parse_apply(res)
            if code == "200" and new_tok:
                cred["token"] = str(new_tok)
                save_cred_atomic(cred_path, cred)
                return True, "续期成功"
            return (code in ("200", "301")), f"code={code}"

        def run_locked(fn):
            with open(LOCK_FILE, "a+", encoding="utf-8") as fp:
                try:
                    fcntl.flock(fp.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
                except BlockingIOError:
                    return 0  # 已有实例在跑，直接跳过防覆盖凭据
                try:
                    return fn()
                finally:
                    fcntl.flock(fp.fileno(), fcntl.LOCK_UN)
        ```
   5. 先手动运行一次再挂唯一一条计划任务（如 `*/25 * * * *`）。续期、查询或推送任一环节失败，都保留屏幕上次值并记录不含凭据的错误摘要。
4. **纯手机党兜底**：用快捷指令 / 安卓自动化读取用户主动分享的账单，或弹出输入框录入后 POST：
   ```json
   {"type": "gas", "balance": 80.00}
   ```

- **验收标准**：先确认是物联网远传表；NAS 方案重启后凭据文件仍仅属主可读（`600`），仅存在唯一一条定时任务（`crontab` 与 `systemd timer` 无重复），并发排他锁生效，续期与查询各成功一次，屏幕余额与官方账单一致。
- **失败怎么办**：IC 卡表立即劝退线上查询；物联网表若突然报 `-20101` 登录失效，先按 4 项硬加固核查是否踩中「整 1h 周期共振」「双调度并发写坏凭据」或「微信反复重登小程序顶号」，修复后再重新走一次官方登录与初始凭据更新，严禁高频死循环重试；接口无余额字段时改推用量或手动录入，不编造余额。

### 4.6 板块 C：想装 HA 玩高级功能（L3/L4）四步剧本

> 已有 HA 的用户直接跳到第 4 小步。完整 Compose、镜像加速和排障只看 [`docs/NAS_AND_HA_GUIDE.md`](./docs/NAS_AND_HA_GUIDE.md)，本剧本负责顺序与验收。

#### 第 1 小步：盘点硬件，先利用现有设备

1. 一次问清：是否有 24 小时开机的群晖、威联通、绿联、飞牛、旧电脑、迷你主机、N1 或树莓派；记录 CPU 架构、内存、剩余存储、能否运行 Docker。
2. 有可用设备就不再买硬件。完全没有时，先保留 L1 + 手机自动化；只有用户明确愿意购买，才比较百元级二手 N1 / 低功耗迷你主机等方案，并说明树莓派加电源、存储后的总成本。

- **验收标准**：得到一张「设备、是否常开、Docker / HAOS 路线、存储位置」清单，用户确认后再安装。
- **失败怎么办**：没有常开设备或设备性能不明确，不强行部署；先交付 L1，后续再补 HA。

#### 第 2 小步：选择安装模板并启动

1. 有 Docker 的 NAS / 旧电脑：复制 `docs/NAS_AND_HA_GUIDE.md` 的 `docker-compose.yml`，按该文完成配置目录持久化、镜像加速、8123 放行与启动。
2. 专用小主机 / 树莓派：优先考虑 HAOS，获得完整附加组件与一体化升级体验；不要把 Container 的 Compose 步骤套到 HAOS 上。
3. Docker 服务需设为开机启动，Compose 的 `restart: unless-stopped` 才能配合实现容器自动恢复。

- **验收标准**：`docker compose ps` 显示容器运行，浏览器能打开 `http://<HA主机IP>:8123`；重启宿主机后 HA 自动恢复。
- **失败怎么办**：执行 `docker compose logs --tail 100 homeassistant`，按配置参考逐项查权限、时区、host 网络、端口占用和首次启动耗时；不反复删除配置目录。

#### 第 3 小步：初始化与基础品牌接入

1. 打开 `http://<HA主机IP>:8123`，创建房主账号并完成初始化。
2. 按实际设备品牌接入：米家优先核对官方 Xiaomi Home 集成，需要更广设备支持再选 Xiaomi Miot Auto；美的选择对应官方或成熟社区集成。
3. 需要社区集成时再安装 HACS，然后安装第 4.4 步选定的国网 / 南网插件。每装一个集成就验证一次，不一次堆完全部插件。

- **验收标准**：目标设备在 HA「设置 → 设备与服务」中在线；至少一个实体状态会随设备或官方 App 更新。
- **失败怎么办**：先查集成支持的地区、账号体系与 HA 版本，再看日志；插件报错只回滚刚安装的这一个，不清空整个 HA 配置。

#### 第 4 小步：一键接通屏保并排版

1. 在 HA「头像 → 安全 → 长期访问令牌」创建令牌，仅放入用户本地受控配置。通过 `POST /api/v1/config` 先接通 HA 地址（协议见 `API_PROTOCOL.md` 第 4 节）：
   ```bash
   curl -X POST "http://<屏幕IP>:8899/api/v1/config" \
     -H "Content-Type: application/json" \
     -d '{"ha_enabled":true,"ha_url":"http://192.168.1.10:8123","ha_token":"<HA_TOKEN>"}'
   ```
2. AI 带刚生成的 Bearer 令牌调用 `GET <HA_URL>/api/states` 扫描真实实体，优先筛选：水电燃气余额与用量、空净 / 扫地机滤芯耗材、门锁与传感器低电量、室内温湿度。先给用户中文清单勾选，再用第 4.2 步的 `config-ha` 或 `POST /api/v1/config` 更新 `ha_entities`，不要直接写示例实体。
3. 读取 `AI_LAYOUT_GUIDE.md`，按第 3 步探测到的分辨率生成 Bento `layout` JSON，用 `python3 tools/zhabaoctl.py set-layout --device-ip <屏幕IP> --json-str '<layout>' --json` 下发。

- **验收标准**：`config-ha` 或配置请求成功；屏幕上水电燃气、滤芯、低电量、温湿度与 HA 当前值一致；布局不重叠、不越界，重点卡片清晰可见。
- **失败怎么办**：`401` 就重新生成令牌；超时就查 HA 地址、同网段和 8123 放行；没有实体就回到第 3 小步查集成；布局返回 `ok:false` 就按 `fix_hint` 修正后重发。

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

---

## 本次核心避坑索引（部署进阶功能或门禁场景必读）

| 场景 | 必读 / 必做 |
|---|---|
| 连不上设备、扫不到 5555、USB 没反应 | 按本文第 3 步 + [`docs/DEVICE_CONNECT_GUIDE.md`](./docs/DEVICE_CONNECT_GUIDE.md) 第 3 步速查表 |
| 装交互屏保后**门铃呼叫 / 原厂来电被屏保压住看不到视频** | [`docs/ADVANCED_AND_PITFALLS.md`](./docs/ADVANCED_AND_PITFALLS.md) 避坑 1（客户端 fail-safe + 守护进程保活 + `saverPinned` 8 秒超时三件套） |
| 门禁面板弹出「已连接到无线调试」怕家人误触断联 | 同文档避坑 2（通知抑制 / 装完关 ADB） |
| 点屏保快捷按钮误跳回原厂主界面 | 同文档避坑 3（触摸分区拦截 + `saverPinned` 锁定配合） |
| 想做交互按钮 / 多页轮播 / 侧边快捷控制卡 | 同文档「一、最新进阶功能范本」 |
| 物业专网隔离、纯充电线、低内存面板后台保活 | 同文档避坑 4 |
| 要接入物业面板自带的**呼梯按钮** | 同文档「物业面板自带呼梯功能 · 三档无痛接入法（For AI）」（优先 `adb logcat` 抓原厂底层信号复发，最傻瓜才用坐标点击兜底） |
| 不确定水电燃气/家电数据**要不要抓包** | 同文档「数据源分级总决策表」（免抓包 → 一次性抓包 → 直接劝退；IC 卡/老式机械表直接劝退） |
