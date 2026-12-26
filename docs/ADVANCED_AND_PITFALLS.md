# 进阶交互屏保与门铃防压屏 · 血泪避坑实战录

> 本文全部来自真机长期运行后的脱敏经验总结，示例 IP / 端口 / 指令均为占位符。
> 适合对象：执行进阶功能开发或排障的 AI / 开发者。照抄范式即可避开最常见的高危坑。

---

## 一、最新进阶功能范本（已真机长期跑通）

### 1. 可交互屏保（不退屏保也能操作）

传统屏保只能"只读展示"，一旦点击就退出回到原厂主界面。真机跑通的进阶形态是**双栏可交互全屏屏保**：

- **左栏自定义快捷按钮**：例如「呼叫电梯」「离家联动」「回家场景」等高频操作，点击后**保持屏保不跳回原厂主界面**，只通过系统接口 / 广播 / Home Assistant 服务触发动作，并在按钮上给 1 秒按压反馈。
- **右栏点按手动切页**：无需干等自动轮播，点按右侧区域立即切到下一页 / 上一页；双击或边缘区域进入设置页。
- 核心实现要点：
  1. 全屏窗口拦截全部触摸事件（`onTouch` / `dispatchTouchEvent` 返回 `true`），仅把触摸坐标路由到命中的热区；
  2. 点击触发的动作必须是**异步、非跳转型**（广播、HTTP、本地 RPC、HA service call），绝不 `startActivity` 拉起原厂主页或退出屏保；
  3. 每次交互后置 `saverPinned=true` 并**限定 8 秒内有效**（见本文避坑 1），既防误退，又避免交互瞬间被原厂界面抢焦点。

```jsonc
// 脱敏布局配置示意（仅为思路，不是固定协议）
{
  "interactive": true,
  "left_buttons": [
    {"id": "call_lift",  "label": "呼叫电梯", "action": "scene.trigger", "payload": {"scene": "call_lift"}},
    {"id": "leave_home", "label": "离家模式", "action": "scene.trigger", "payload": {"scene": "leave_home"}}
  ],
  "right_page_tap": {"enabled": true, "hotzone": "right_40pct"},
  "pin_timeout_ms": 8000
}
```

> 具体触发动作请对接你自己的物业设备接口 / Home Assistant / 开放 HTTP 协议，仓库不内置任何私有硬件指令。

### 2. 高信息密度多页轮播架构

单屏塞不下所有指标，正确做法是 **「固定核心区 + 右侧多页轮播」**，所有数据源统一走开放卡片协议或 HA 实体：

- **核心固定区**：水电燃气余额与剩余天数、天气、油价、金价（现有能力）。
- **全屋耗材与传感器**：扫地机/洗碗机/净水器/空净滤芯剩余寿命，各房间 CO2 浓度、温湿度传感器（HA 扫描实体后推送或直连）。
- **右栏自定义多页轮播**：股市大盘、行业风向标、城市楼市去化等任意数据源，每页独立卡片与停留时长，支持「N 页自动轮播 + 点按手动切换」。
- 架构建议：
  - 左侧 60%–70% 放高优先常驻卡片，右侧 30%–40% 为轮播页容器，**不要把全部指标堆成一屏小字**；
  - 每类数据独立 `card_id`、独立 `ttl_sec`，断更时留上次有效值并展示「数据陈旧」角标，绝不归零；
  - 轮播页可配置 `page_interval_sec`，点按后暂停自动轮播 30 秒再恢复。

### 3. 主界面侧边快捷控制卡（与原厂界面和谐共存）

目标：**退屏保回到原厂主页时自动浮出 2×2 快捷控制卡，进入屏保自动隐藏**，不遮挡原厂原有内容。

- 2×2 卡片放最常用的 4 个动作（如呼叫电梯、开关场景、静音、切页）。
- 显隐逻辑：监测屏保进程心跳 / 当前前台窗口：
  - 屏保前台（`SHOW` 状态）→ 立即隐藏控制卡；
  - 回到原厂 Launcher 且屏保已退出 → 显示控制卡（浅色半透明、贴侧边、不抢焦点，触摸事件只覆盖卡片区域）。
- 关键点：控制卡窗口 `size` 只占卡片实际区域（不要全屏透明层），否则会挡住原厂页面的点击；同时避免常驻高 z-order，减少原厂门铃页被压风险。

---

## 二、血泪避坑实战录（照抄即避雷）

### 1. 【最高危】门铃呼叫 / 原厂来电被自定义屏保悬浮窗压住看不到视频

**现象**：家里有人按门铃，面板能听到/感觉到原厂门铃页已经拉起，但屏幕仍停留在自定义屏保，**视频画面完全看不到**，家人以为门锁坏了。

**根因链**（缺一环就会复发）：

1. 自定义屏保全屏悬浮窗 z-order 很高，靠**轮询本地状态守护进程**（如 `DoorRpcDaemon`）返回的模式（`SHOW` / `HIDE` / 门铃唤醒）决定显隐；
2. 面板内存紧张时，系统 LMK（Low Memory Killer）把守护进程杀掉且**没有保活**；
3. 客户端 RPC 断连后，`catch` 里**只静默 `sleep` 不隐藏窗口**，屏保就「冻死」在最顶层，把正常拉起展示视频的原厂门铃页死死压住；
4. 另外，交互时点击屏保按钮/切页设置 `saverPinned` 防止误退，但某些状态分支漏了超时释放，切页瞬间也会短暂压屏。

**双保险根治范式（三件套全部落地，缺一不可）**：

#### ① 客户端断连 fail-safe：RPC 连续失败 ≥2 次（约 2 秒）立即隐藏全屏悬浮窗

```java
// 客户端轮询循环（精简示意）
int failCount = 0;
final Handler mainHandler = new Handler(Looper.getMainLooper());

while (running) {
    try {
        DaemonState state = rpc.queryState();  // 向本地守护进程查询当前状态
        failCount = 0;
        mainHandler.post(() -> applyState(state)); // applyState 内必须带 saverPinned 超时闸
    } catch (Exception e) {                     // 断连 / 超时 / 守护进程被杀
        failCount++;
        if (failCount >= 2) {                   // 连续 2 次失败（约 2 秒）→ 立刻 fail-safe
            mainHandler.post(() -> {
                hideFullscreenOverlay();        // 主动隐藏全屏悬浮窗，露出原厂门铃视频页
                clearPinned();                  // 清空锁定态，防止屏保“冻死”在最顶层
            });
        }
    }
    try { Thread.sleep(1000); } catch (InterruptedException ignored) { break; }
}
```

> 铁律：`catch` 分支**绝对禁止只 `sleep` 或只打日志**，必须有「连续失败 → 主线程隐藏窗口」的兜底。

#### ② 守护进程幂等保活：每 5–10 分钟 `PING` 检测，失活即 `setsid` 拉起且避免多开

```sh
#!/system/bin/sh
# 保持定时任务每 5–10 分钟执行一次（如 */5 * * * *）。幂等：存活则什么都不做。
DAEMON_BIN=/data/local/tmp/DoorRpcDaemon
DAEMON_PORT=19000
LOCK_DIR=/data/local/tmp

ping_daemon() {
  (printf 'PING\n'; sleep 0.2) | nc -w 1 127.0.0.1 "$DAEMON_PORT" 2>/dev/null | grep -q PONG
}

if ! ping_daemon; then
  # 防止并发重复拉起：已存在同名进程或持有锁文件则跳过
  if [ ! -f "$LOCK_DIR/door_daemon.lock" ] && [ -z "$(pidof DoorRpcDaemon 2>/dev/null)" ]; then
    touch "$LOCK_DIR/door_daemon.lock"
    setsid "$DAEMON_BIN" >/dev/null 2>&1 &
  fi
fi
```

> 若守护进程使用端口，再加一层端口占用检测（`nc -z 127.0.0.1 $DAEMON_PORT`）避免重复绑定；守护进程启动后自行清理过期锁文件。

#### ③ 交互防误退锁（`saverPinned`）必设 8 秒超时上限（所有状态分支都要过闸）

```java
static final long PIN_TIMEOUT_MS = 8000; // 8 秒强制释放

void refreshPinned(long now) {
    if (saverPinned && now - pinnedAt > PIN_TIMEOUT_MS) {
        saverPinned = false; // 超时强制解锁，杜绝切页瞬间短暂压屏
    }
}

void applyState(DaemonState state) {
    long now = SystemClock.elapsedRealtime();
    refreshPinned(now);            // 先过超时闸，再判状态（SHOW 分支同样必须先执行！）
    if (state.mode == Mode.SHOW) {
        if (saverPinned) { keepOverlayShown(); }  // 交互保护窗口内留在屏保
        else { hideOverlayForIncomingCall(); }     // 让原厂门铃/来电页正常展示
        return;
    }
    // ... HIDE / OTHER 分支同样先调用 refreshPinned(now)
}
```

**验收方法**：装好后人为 `kill` 守护进程 + 模拟门铃来电，**2–3 秒内必须看到原厂门铃视频页**；再连续点切页按钮，确认切页瞬间不会压住来电页。

---

### 2. 消除门禁面板「已连接到无线调试」弹窗，防家人误触断联

**现象**：无线 ADB 连上后，面板下拉通知栏常驻「已连接到无线调试 / Wireless debugging connected」，家人顺手点一下「断开」或「停用」，屏幕立刻断连，远程维护失效。

**处理思路（按推荐优先级）**：

1. **装完即关 ADB**：屏保运行不依赖 ADB（`dream` / 本地卡片推送都不需要），交付时在设备开发者选项里关闭「无线调试 / USB 调试」，从根源消除通知；
2. **若必须长期保留无线调试**：用通知监听服务自动取消该通知（监听包名 `com.android.systemui` 中标题含「无线调试」的通知并 `cancel`），或部分 ROM 尝试 `adb shell settings put global adb_notify 0`（各厂商支持不一，失败就退回方案 1 或 2 的通知监听）；
3. 对面板做「防误触」：通知栏折叠 / 隐藏下拉面板，或仅保留屏保全屏层，减少家人误点机会。

---

### 3. 点屏保交互按钮，意外跳回原厂主界面

**现象**：自定义屏保里点了「呼叫电梯 / 切页」按钮，动作本身执行了，但屏幕却退回原厂主界面，屏保消失。

**根因**：全屏悬浮窗没有完整消费触摸事件，或按钮回调里 `startActivity`、`finish()`、`performClick` 冒泡到下层原厂窗口，触发原厂 Launcher 抢回前台。

**正确配合方式**：

1. **触摸分区拦截**：全屏窗口 `dispatchTouchEvent` 始终返回 `true`（或至少把非热区触摸也消费掉），先按坐标命中热区再分发动作，杜绝触摸穿透；
2. **`saverPinned` 锁定**：按钮按下即置 `saverPinned=true` + `pinnedAt=now`，让窗口保持屏保态 8 秒（强制超时上限），期间即使原厂窗口尝试切前台也优先被屏保压住；
3. **动作非跳转型**：按钮回调只发广播 / HTTP / HA 服务调用，不调用任何 `startActivity` / `finish`；不要在按钮回调里 `recreate()` 视图；
4. 切页同理：切页只改本地页码并刷新画布，同时刷新 `pinnedAt` 但受 8 秒上限约束。

---

### 4. 其他实战踩坑速查

| 坑 | 表现 | 解法 |
|---|---|---|
| **物业专网隔离** | 电脑和门禁看着都在"网里"，但永远扫不到 5555 / 连不上 | 门禁必须切到**家里路由器 Wi-Fi**；路由器关闭 AP 隔离 / 客户端隔离；在路由器后台确认门禁拿到同网段 `192.168.x.x` 地址并绑定静态 IP |
| **纯充电线无数据脚** | USB 插上电脑完全没反应，`adb devices` 永远为空 | 换一根确定能传数据的线；USB 用途切到「文件传输（MTP）」；Windows 装厂商驱动 |
| **低内存面板后台保活** | 运行一段时间后屏保刷新停更 / 守护进程消失了 | ① 前台服务 + 常驻通知提升进程优先级；② 关闭电池优化 / 加入省电白名单；③ 守护进程配定时 `PING` 幂等拉起（本文避坑 1②）；④ APK 保持极轻（纯原生 Java、0 WebView、常驻内存控制在 35MB 内）；⑤ 避免高频定时拉大图 |
| **无线调试连接失效** | 某天 `adb connect` 失败 | 面板重启后无线调试可能自动关闭，需在设备上重新打开；装完后本就不依赖 ADB 日常运行 |
| **交互按钮误触频发** | 家人路过碰到按钮就触发场景 | 给危险动作（如呼叫电梯）加 2 次确认或短按 800ms 生效，热区之间留 8–12px 安全间距 |

---

## 交付前自检清单

- [ ] 高 z-order 悬浮窗已实现 RPC 连续失败 ≥2 次的 fail-safe 隐藏；
- [ ] 守护进程有每 5–10 分钟 `PING` 幂等保活且不会重复多开；
- [ ] `saverPinned` 所有状态分支（尤其 `SHOW`）都有 8 秒强制超时释放；
- [ ] 门铃/来电实测：杀守护进程后 2–3 秒内露出原厂视频页；
- [ ] 交互按钮不会导致跳回原厂主界面，触摸分区完整拦截；
- [ ] 交付后关闭设备 ADB / 消除无线调试通知，防家人误触断联；
- [ ] 所有个人真实 IP、密码、住址、私有硬件指令均未写入仓库或公开文档。
