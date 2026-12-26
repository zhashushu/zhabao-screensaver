# 渣宝屏保助手 · Claude Code 入口

本项目**强制执行根目录 `AGENTS.md` 中的硬门禁流程**，禁止跳过 Step 1 提问直接执行。

唯一顺序：
1. Step 0（只读）：运行 `python3 tools/zhabaoctl.py discover --json`，不改任何文件。
2. Step 1（HARD STOP）：一次性向用户问清 `AGENTS.md` 列出的 5 项（设备与连接条件 / NAS 与 HA / 城市与模块含呼梯 / UI 风格 / 交互预期），**未获答复前禁止改代码、装包或跳过确认**。
3. Step 2：拿到答复后严格按 `AI_INSTALL.md` + `docs/DEVICE_CONNECT_GUIDE.md` + `docs/ADVANCED_AND_PITFALLS.md` 执行。

完整操作剧本见 `AI_INSTALL.md`；硬门禁原文见 `AGENTS.md`。
