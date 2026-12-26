# 渣宝屏保助手（ZhaBao ScreenSaver）

> **把吃灰旧手机、闲置平板、客厅电视、小区门禁面板、智能中控屏，1 分钟变成零广告、超低内存的家庭信息屏保看板。**

> ### 🤖 给 AI 的强制启动协议（仅贴仓库链接时必读）
> **（硬门禁，对所有 AI Agent 生效，禁止跳过 Step 1 直接干活）**
> 1. **Step 0（只读探测）**：先运行 `python3 tools/zhabaoctl.py discover --json`（只读，不改任何文件）。
> 2. **Step 1（HARD STOP，必须先问清 5 项）**：在用户明确答复前**禁止修改代码、禁止装包、禁止跳过确认**。请**一次性合并发问**：
>    ① **设备与连接条件**：墙上嵌入式门禁/中控屏、旧手机/旧平板、还是电视/盒子？有 USB 口吗？和电脑在同一 Wi-Fi/路由器下吗？
>    ② **家里基础设施**：有没有 24 小时开机的 NAS / 软路由 / 树莓派？有没有装 Home Assistant（HA）？
>    ③ **所在城市与想展示的内容**：城市（天气/油价）、想看哪些模块（水电燃气、天气油价金价、全屋耗材/环境传感器、自定义多页轮播如股市/行业，以及**是否需要接入物业自带的呼梯按钮**）？
>    ④ **UI 视觉风格**：`door`（中式暗夜）/ `light`（现代白板）/ `oled`（OLED 纯黑防烧屏）/ **昼夜自动切换** / **L4 高定风格**（摩根高定暗夜金属、极客风，或发参考图先出预览图确认）？
>    ⑤ **交互预期**：只做纯展示屏保，还是要在屏保里直接点快捷按钮/手动切页？
> 3. **Step 2（按图索骥）**：拿到答复后再读 [`AI_INSTALL.md`](./AI_INSTALL.md)、[`docs/DEVICE_CONNECT_GUIDE.md`](./docs/DEVICE_CONNECT_GUIDE.md)、[`docs/ADVANCED_AND_PITFALLS.md`](./docs/ADVANCED_AND_PITFALLS.md) 执行；严禁跳过提问直接输出安装命令或猜测设备。
> 4. 机器可读硬门禁原文见 [`AGENTS.md`](./AGENTS.md)，Claude Code 入口见 [`CLAUDE.md`](./CLAUDE.md)。

![渣宝屏保助手多设备效果图](./docs/previews/00_showcase_all.png)

---

## 🚀 一句话让你的 AI 帮你装（最快 1 分钟上手）

**把下面这句话直接复制发给你的 AI**（豆包 / WorkBuddy / Cursor / Antigravity / OpenClaw 等均可）：

```text
请访问 https://github.com/zhashushu/zhabao-screensaver 并严格按里面的 AI_INSTALL.md 剧本执行：先问清我的安卓设备型号和家里有没有 NAS / Home Assistant，教我开启 ADB（如需），再一键帮我装好约 44KB 安装包并按屏幕尺寸自动排好版。帮我接通我所在城市的水电燃气自动更新；如果我想装 Home Assistant 玩高级功能，请帮我评估并一步步部署。
```

> **不想折腾电脑？** 旧手机 / 普通平板直接去 [Releases](https://github.com/zhashushu/zhabao-screensaver/releases/latest) 下载 `ZhaBaoScreenSaver.apk`（仅约 44 KB）安装，打开 App 即可用同一 Wi-Fi 下手机扫码配置。
>
> **连不上设备 / 开不了 ADB？** AI 先跑 `python3 tools/zhabaoctl.py discover --json` 自动盲扫同网段设备 → 按 [🔌 30 秒连机指南](./docs/DEVICE_CONNECT_GUIDE.md) 2 问分流（USB 直连 / 无线 ADB / 电视 5555 盲扫 / 免 ADB 网页下载退路）。

<details>
<summary><strong>📤 想分享给朋友 / 群友？直接复制这段</strong></summary>

```text
把吃灰旧手机 / 平板 / 门禁 / 电视改成家庭信息屏的小工具开源了（45KB 免费无广告）：
GitHub：https://github.com/zhashushu/zhabao-screensaver

不会折腾直接把下面这句发给你的 AI（豆包 / Kimi / DeepSeek / Cursor / OpenClaw 都行）：
“帮我按 GitHub 仓库 zhashushu/zhabao-screensaver 里的 AI_INSTALL.md，把我家旧手机/平板/门禁改成家庭信息屏保，并帮我接通本地水电燃气自动更新。”
```

</details>

---

## 🧭 四种家庭环境怎么装？（对号入座，全员共用同一 ~44KB APK）

| 你的环境 | 推荐路线 | 装完能显示什么 | 详细指引 |
|---|---|---|---|
| **L1 · 没 NAS 也没 HA（纯单机）** | 屏幕单机运行 + 手机扫码配网 | 油价、金价、天气、水电燃气余额与剩余天数（**v1.1 支持分城水务免登自动抓取，长沙首发实测**；其余城市支持手动/快捷指令写入） | [`AI_INSTALL.md`](./AI_INSTALL.md) |
| **L2 · 有 NAS，没 HA** | 屏幕 APK + NAS 跑零依赖推送脚本 | L1 全部 + NAS 负载/磁盘/自定义脚本卡片（股票、影视、快递、3D 打印等） | [`NAS_AND_HA_GUIDE.md`](./docs/NAS_AND_HA_GUIDE.md) |
| **L3 · 有 HA，没 NAS** | 屏幕 APK 原生直连 HA API | L1 全部 + 全屋耗材、空净滤芯、门锁/传感器低电量（AI 自动扫描实体，免手抄） | [`NAS_AND_HA_GUIDE.md`](./docs/NAS_AND_HA_GUIDE.md) |
| **L4 · NAS + HA 双全（满血版）** | HA 供全屋数据 + NAS 聚合或高定整屏渲染 | 多卡片聚合推送，或切换 `remote_image` 模式由 NAS 每 30 秒渲染高定整屏 PNG 上屏 | [`NAS_AND_HA_GUIDE.md`](./docs/NAS_AND_HA_GUIDE.md) |

---

## 核心亮点

- **极致轻量化**：纯原生 Android Java（0 WebView、0 跨端框架、0 第三方库），v1.1 APK 仅 **44.5 KB**（45,545 B），常驻内存 **25–35 MB**，**1 GB 内存老门禁也能丝滑单机跑**。
- **v1.1 分城水务免登自动抓取**：手机扫码配置页（`:8899`）选择水务城市并填户号、点击「测试抓取」即可开启自动读数（**长沙水业首发实测，免登录永不过期**）；户号仅落应用私有目录不上传；抓取出错自动保留上次有效余额并显示轻量「数据陈旧」角标，绝不空白或归零。其他城市继续支持手动/外部推送，欢迎查看 [`WATER_ADAPTERS.md`](./WATER_ADAPTERS.md) 提交 PR 适配。
- **零 NAS / 零 HA 开箱即用**：内置全国省市油价、上海金价、实时天气、水电燃气余额与剩余天数预警；自带手机扫码配置页，无需电脑、无需 Docker。
- **AI 自主多屏排版**：内置声明式 Bento 网格引擎，AI 读取 [`AI_LAYOUT_GUIDE.md`](./AI_LAYOUT_GUIDE.md) 即可按电视 / 平板 / 带鱼门禁 / 方屏 / 旧手机自由排布与调字号；内置「中式暗夜 / 现代白板 / OLED 纯黑防烧屏」三套主题。
- **专为 AI 安装设计（For AI）**：普通人不用敲命令，AI 会自动问清你的设备型号、上网搜开启 ADB 方法手把手教你打开，并一键完成安装与验收。
- **开放卡片协议**：预留标准 HTTP JSON 推送接口与 Home Assistant 直连，有 NAS / HA 的玩家让 AI 一句话就能把燃气自动续期、股票、快递、耗材等任意数据推上屏。

---

## 多设备效果实览

| 小区超宽带鱼门禁屏（中式暗夜） | 客厅电视（OLED 纯黑大字） |
|---|---|
| ![带鱼门禁屏](./docs/previews/01_door_ultrawide.png) | ![客厅电视](./docs/previews/03_tv_oled.png) |

| 横屏平板 / Pad（现代白板 Bento） | 吃灰旧手机（竖屏流式 9:19.5） |
|---|---|
| ![横屏平板](./docs/previews/02_tablet_bento.png) | ![竖屏旧手机](./docs/previews/04_phone_portrait.png) |

---

## 适用设备

| 设备类型 | 最低要求 | 推荐运行方式 |
|---|---|---|
| **旧手机 / 旧平板 / 中控屏 / 电视** | Android 7.0+，1GB 内存，连 Wi-Fi | 直接安装 APK，点「全屏看板」或设为系统屏保 |
| **小区安卓门禁面板**（狄耐克/立林/冠林/NEXHome 等） | Android 7.0+，1GB 内存，连家里 Wi-Fi，可开一次 ADB 或 U 盘装包 | `zhabaoctl install` 一键装包，启用系统屏保（免 root，来电秒退），装完可关 ADB |

---

## 核心文档导航

- [`docs/DEVICE_CONNECT_GUIDE.md`](./docs/DEVICE_CONNECT_GUIDE.md)：🔌 **30 秒连机指南**（`zhabaoctl discover` 自动盲扫 + 2 问分流决策树 + 免 ADB 终极退路 + 高频报错速查）。
- [`docs/ADVANCED_AND_PITFALLS.md`](./docs/ADVANCED_AND_PITFALLS.md)：🚀 **进阶交互屏保与门铃防压屏血泪避坑录**（可交互按钮 / 多页轮播 / 侧边快捷控制卡 + 门铃被悬浮窗压住的三件套根治方案）。
- [`AI_INSTALL.md`](./AI_INSTALL.md)：面向 AI（豆包 / WorkBuddy / Cursor 等）的防呆安装剧本（内置 L1–L4 自动分流、L1 水务自动抓取与 L2+ 燃气代劳剧本）。
- [`WATER_ADAPTERS.md`](./WATER_ADAPTERS.md)：全国城市水务免登适配表（长沙首发实测）与社区 PR 贡献规范。
- [`docs/NAS_AND_HA_GUIDE.md`](./docs/NAS_AND_HA_GUIDE.md)：NAS / Home Assistant 进阶接入、HA Docker 部署模板与实体自动发现指南。
- [`tools/nas_pusher_example.py`](./tools/nas_pusher_example.py)：零第三方依赖的 NAS 7×24 推送模板脚本（群晖 / 飞牛 / Docker 通用）。
- [`AI_LAYOUT_GUIDE.md`](./AI_LAYOUT_GUIDE.md)：多屏幕 AI 自主 Bento 网格排版指南。
- [`SKILL.md`](./SKILL.md)：标准 Agent Skill 定义文件（支持自动加载技能的客户端直接识别）。
- [`API_PROTOCOL.md`](./API_PROTOCOL.md)：开放卡片 Push API 与 Home Assistant 接入协议。
- [`DEVICES.md`](./DEVICES.md)：全国安卓门禁与屏幕兼容性清单（欢迎提 PR 共建）。

---

## 开源协议

本项目基于 [MIT License](./LICENSE) 开源。水电燃气等外部数据接口仅供个人家庭设备自查使用。
