# 渣宝屏保助手（ZhaBao ScreenSaver）

> **把吃灰旧手机、闲置平板、客厅电视、小区门禁面板、智能中控屏，1 分钟变成零广告、超低内存的家庭信息屏保看板。**

![渣宝屏保助手多设备效果图](./docs/previews/00_showcase_all.png)

- **极致轻量化**：纯原生 Android Java（0 WebView、0 跨端框架），APK 仅 **40 KB**，常驻内存 **25–35 MB**，**1 GB 内存老门禁也能丝滑单机跑**。
- **零 NAS / 零 HA 开箱即用**：内置全国省市油价、上海金价、实时天气、水电燃气余额与剩余天数预警；自带手机扫码配置页，无需电脑、无需 Docker。
- **AI 自主多屏排版**：内置声明式 Bento 网格引擎，用户的 AI 读取 [`AI_LAYOUT_GUIDE.md`](./AI_LAYOUT_GUIDE.md) 即可按电视 / 平板 / 带鱼门禁 / 方屏 / 旧手机自由排布与调字号；内置「中式暗夜 / 现代白板 / OLED 纯黑防烧屏」三套主题。
- **专为 AI 安装设计（For AI）**：普通人不用敲命令，AI 会自动问清你的设备型号、上网搜开启 ADB 方法手把手教你打开，并一键完成安装与验收。
- **开放卡片协议**：预留标准 HTTP JSON 推送接口与 Home Assistant 直连，有 HA / NAS / 3D 打印机 / 自建脚本的玩家，让 AI 一句话就能把任意数据推上屏。

---

## 多设备效果实览

| 小区超宽带鱼门禁屏（中式暗夜） | 客厅电视（OLED 纯黑大字） |
|---|---|
| ![带鱼门禁屏](./docs/previews/01_door_ultrawide.png) | ![客厅电视](./docs/previews/03_tv_oled.png) |

| 横屏平板 / Pad（现代白板 Bento） | 吃灰旧手机（竖屏流式） |
|---|---|
| ![横屏平板](./docs/previews/02_tablet_bento.png) | ![竖屏旧手机](./docs/previews/04_phone_portrait.png) |

---

## 一键让 AI 帮你装（复制发给你的 AI）

> 请读取本项目根目录的 `AI_INSTALL.md`，严格按照里面的状态机步骤，调用 `tools/zhabaoctl.py` 帮我检测环境、询问我的偏好，并完成「渣宝屏保助手」的安装、配置与验收。

---

## 适用设备

| 设备类型 | 最低要求 | 推荐运行方式 |
|---|---|---|
| **旧手机 / 旧平板 / 中控屏 / 电视** | Android 7.0+，1GB 内存，连 Wi-Fi | 直接安装 APK，点「全屏看板」或设为系统屏保 |
| **小区安卓门禁面板**（狄耐克/立林/冠林/NEXHome 等） | Android 7.0+，1GB 内存，连家里 Wi-Fi，可开一次 ADB 或 U 盘装包 | `zhabaoctl install` 一键装包，启用系统屏保（免 root，来电秒退），装完可关 ADB |

---

## 核心文档导航

- [`AI_INSTALL.md`](./AI_INSTALL.md)：面向 AI（豆包 / WorkBuddy / Cursor 等）的 ≤140 行防呆安装剧本。
- [`SKILL.md`](./SKILL.md)：标准 Agent Skill 定义文件（支持自动加载技能的客户端直接识别）。
- [`API_PROTOCOL.md`](./API_PROTOCOL.md)：开放卡片 Push API 与 Home Assistant 接入协议。
- [`DEVICES.md`](./DEVICES.md)：全国安卓门禁与屏幕兼容性清单（欢迎提 PR 共建）。

---

## 开源协议

本项目基于 [MIT License](./LICENSE) 开源。水电燃气等外部数据接口仅供个人家庭设备自查使用。
