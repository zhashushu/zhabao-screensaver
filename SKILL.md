---
name: zhabao-screensaver
description: 安装、配置、调试「渣宝屏保助手」通用安卓屏幕/门禁屏保看板，或通过开放卡片协议向屏保推送自定义数据（含 Home Assistant 接入）。触发词：渣宝屏保、门禁屏保、旧手机看板、安装屏保助手、推送卡片到屏保。
---

# 渣宝屏保助手 · Agent Skill

本技能用于自动化完成「渣宝屏保助手（ZhaBao ScreenSaver）」的环境检测、安卓设备/门禁探测、免 root 安装、配置注入与自定义卡片推送。

## 执行规范

1. **安装与初始化**：严格遵循同目录 [`AI_INSTALL.md`](./AI_INSTALL.md) 的 5 步状态机，调用 `python3 tools/zhabaoctl.py <子命令> --json`。首次安装必须先确认用户设备品牌型号，优先查 `DEVICES.md` 并主动联网搜索该型号开启 ADB / 工程模式的方法，手把手教用户开启后再执行探测与安装。
2. **自主多屏排版**：探测设备后，阅读 [`AI_LAYOUT_GUIDE.md`](./AI_LAYOUT_GUIDE.md)，按屏幕尺寸与观看距离（电视 / Pad / 带鱼门禁 / 方屏 / 竖屏手机）生成 Bento 网格布局，调用 `zhabaoctl.py set-layout` 下发。
3. **禁止手改配置或源码**：优先使用 `zhabaoctl.py` 原子命令和内置 HTTP API（默认端口 `8899`）。
4. **接入 Home Assistant 或任意自定义数据源**：读取同目录 [`API_PROTOCOL.md`](./API_PROTOCOL.md)，通过 `POST /api/v1/cards/{card_id}` 推送标准 JSON 卡片，或通过 `POST /api/v1/config` 配置 HA 直连。
5. **遇错自愈**：所有命令均返回 JSON，若 `"ok": false`，必须优先依据 `"fix_hint"` 字段提示修复，不要盲目重装环境。
