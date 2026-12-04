#!/usr/bin/env python3
"""渣宝屏保助手（ZhaBao ScreenSaver）For AI 零依赖安装与自检 CLI。

专为豆包 / WorkBuddy / Cursor / Antigravity 等 AI 执行设计：
- 纯 Python 3 标准库，Windows / macOS / Linux / NAS 通用
- 全子命令输出结构化 JSON，失败必带中文 fix_hint 自愈提示
"""

import argparse
import json
import os
import platform
import re
import shutil
import subprocess
import sys
import urllib.error
import urllib.request
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
DEFAULT_APK = ROOT_DIR / "dist" / "ZhaBaoScreenSaver.apk"
PKG = "com.zhashu.zhabao.screensaver"


def emit(data: dict, exit_code: int = 0) -> None:
    print(json.dumps(data, ensure_ascii=False, indent=2))
    sys.exit(exit_code)


def run_cmd(args: list, timeout: int = 20) -> tuple:
    try:
        p = subprocess.run(args, capture_output=True, text=True, timeout=timeout)
        return p.returncode, (p.stdout or "").strip(), (p.stderr or "").strip()
    except FileNotFoundError:
        return 127, "", f"command not found: {args[0]}"
    except subprocess.TimeoutExpired:
        return 124, "", f"command timeout after {timeout}s"


def normalize_target(target: str) -> str:
    t = target.strip()
    if re.match(r"^\d+\.\d+\.\d+\.\d+$", t):
        return f"{t}:5555"
    return t


def ensure_adb_connected(adb_bin: str, target: str) -> tuple:
    t = normalize_target(target)
    if ":" in t and re.match(r"^\d+\.\d+\.\d+\.\d+:\d+$", t):
        rc, out, err = run_cmd([adb_bin, "connect", t], timeout=10)
        combined = f"{out} {err}".lower()
        if rc != 0 or ("unable to connect" in combined or "cannot connect" in combined or "refused" in combined):
            return False, t, (out or err)
    rc, out, err = run_cmd([adb_bin, "-s", t, "get-state"], timeout=8)
    if rc != 0 or "device" not in out:
        return False, t, (out or err or "device not online")
    return True, t, "online"


def cmd_doctor(args) -> None:
    adb_bin = shutil.which("adb")
    apk_exists = DEFAULT_APK.is_file()
    apk_size_kb = round(DEFAULT_APK.stat().st_size / 1024.0, 1) if apk_exists else 0.0
    hints = []
    if not adb_bin:
        hints.append("未检测到 adb。若通过旧手机/平板直接装 APK，可忽略此项；若需无线安装门禁面板，请安装 Android Platform-Tools。")
    if not apk_exists:
        hints.append("未找到预编译 APK，请运行 `bash android/build.sh` 编译，或从 GitHub Release 下载 ZhaBaoScreenSaver.apk 放到 dist/ 目录。")
    emit({
        "ok": True,
        "os": platform.system(),
        "python_version": platform.python_version(),
        "python_ok": sys.version_info >= (3, 7),
        "adb_ok": bool(adb_bin),
        "adb_path": adb_bin or "",
        "apk_exists": apk_exists,
        "apk_path": str(DEFAULT_APK) if apk_exists else "",
        "apk_size_kb": apk_size_kb,
        "fix_hint": "；".join(hints) if hints else "环境就绪，可直接进入下一步。",
    })


def cmd_probe(args) -> None:
    adb_bin = shutil.which("adb")
    if not adb_bin:
        emit({
            "ok": False,
            "error": "未找到 adb 命令",
            "fix_hint": "请先安装 Android Platform-Tools（Mac: brew install android-platform-tools；Win: 下载 platform-tools 并加入 PATH）。",
        }, 1)

    ok, target, msg = ensure_adb_connected(adb_bin, args.target)
    if not ok:
        emit({
            "ok": False,
            "target": target,
            "error": f"ADB 连接失败：{msg}",
            "fix_hint": "请确认：1) 电脑与安卓屏幕/门禁在同一局域网 Wi-Fi；2) 设备已开启 USB 调试或网络 ADB 5555 端口；3) 若是门禁屏幕弹了授权框请点允许。",
        }, 1)

    def prop(name: str) -> str:
        _, out, _ = run_cmd([adb_bin, "-s", target, "shell", "getprop", name], timeout=6)
        return out.strip()

    sdk_str = prop("ro.build.version.sdk")
    sdk = int(sdk_str) if sdk_str.isdigit() else 0
    android_ver = prop("ro.build.version.release")
    model = prop("ro.product.model")
    brand = prop("ro.product.brand")

    _, mem_out, _ = run_cmd([adb_bin, "-s", target, "shell", "cat", "/proc/meminfo"], timeout=6)
    mem_total_mb = 0
    mem_avail_mb = 0
    for line in mem_out.splitlines():
        if line.startswith("MemTotal:"):
            m = re.search(r"(\d+)", line)
            if m:
                mem_total_mb = int(m.group(1)) // 1024
        elif line.startswith("MemAvailable:"):
            m = re.search(r"(\d+)", line)
            if m:
                mem_avail_mb = int(m.group(1)) // 1024

    _, wm_out, _ = run_cmd([adb_bin, "-s", target, "shell", "wm", "size"], timeout=6)
    res_match = re.search(r"(\d+)x(\d+)", wm_out)
    width, height = (int(res_match.group(1)), int(res_match.group(2))) if res_match else (0, 0)
    resolution = f"{width}x{height}" if width and height else "unknown"

    _, dpi_out, _ = run_cmd([adb_bin, "-s", target, "shell", "wm", "density"], timeout=6)
    dpi_match = re.search(r"(\d+)", dpi_out)
    dpi = int(dpi_match.group(1)) if dpi_match else 0

    screen_category = "tablet"
    if width and height:
        ratio = width / float(height)
        if ratio >= 2.2:
            screen_category = "ultrawide"
        elif ratio < 0.8:
            screen_category = "phone_portrait"
        elif 0.8 <= ratio <= 1.2:
            screen_category = "square"
        elif width >= 1920 and dpi and dpi <= 320 and ("tv" in model.lower() or "box" in model.lower() or "mi" in brand.lower()):
            screen_category = "tv"
        else:
            screen_category = "tablet"

    compatible = sdk >= 24 and (mem_total_mb == 0 or mem_total_mb >= 700)
    warnings = []
    if sdk < 24:
        warnings.append(f"系统版本 Android {android_ver} (API {sdk}) 低于最低要求 Android 7.0 (API 24)，不支持安装。")
    if 0 < mem_total_mb < 900:
        warnings.append(f"总内存仅 {mem_total_mb}MB，低于推荐的 1GB，运行可能触发系统回收。")

    emit({
        "ok": True,
        "target": target,
        "brand": brand,
        "model": model,
        "android_version": android_ver,
        "android_sdk": sdk,
        "mem_total_mb": mem_total_mb,
        "mem_avail_mb": mem_avail_mb,
        "resolution": resolution,
        "dpi": dpi,
        "screen_category": screen_category,
        "compatible": compatible,
        "recommended_mode": "dream",
        "warnings": warnings,
        "fix_hint": "；".join(warnings) if warnings else f"设备满足要求（屏幕类型: {screen_category}），可按 AI_LAYOUT_GUIDE.md 生成最佳布局并安装。",
    })


def cmd_install(args) -> None:
    adb_bin = shutil.which("adb")
    if not adb_bin:
        emit({"ok": False, "error": "未找到 adb", "fix_hint": "请先安装 adb 工具。"}, 1)

    apk_path = Path(args.apk) if args.apk else DEFAULT_APK
    if not apk_path.is_file():
        emit({
            "ok": False,
            "error": f"找不到 APK 文件：{apk_path}",
            "fix_hint": "请先执行 `bash android/build.sh` 编译生成 dist/ZhaBaoScreenSaver.apk。",
        }, 1)

    ok, target, msg = ensure_adb_connected(adb_bin, args.target)
    if not ok:
        emit({"ok": False, "target": target, "error": f"ADB 未连通：{msg}", "fix_hint": "请检查设备 IP 与网络 ADB 状态。"}, 1)

    rc, out, err = run_cmd([adb_bin, "-s", target, "install", "-r", str(apk_path)], timeout=60)
    if rc != 0 or "success" not in (out + err).lower():
        emit({
            "ok": False,
            "target": target,
            "error": f"APK 安装失败：{out} {err}".strip(),
            "fix_hint": "若提示签名冲突，请先执行 `adb uninstall com.zhashu.zhabao.screensaver` 后重试。",
        }, 1)

    # 静默注入初始配置（通过广播）
    cfg_payload = {
        "city": args.city,
        "theme": args.theme,
        "modules": args.modules,
    }
    if args.remote_image_url:
        cfg_payload["render_mode"] = "remote_image"
        cfg_payload["remote_image_url"] = args.remote_image_url

    cfg_json = json.dumps(cfg_payload, ensure_ascii=False)
    run_cmd([
        adb_bin, "-s", target, "shell", "am", "broadcast",
        "-a", f"{PKG}.ACTION_CONFIGURE",
        "-n", f"{PKG}/.ConfigBroadcastReceiver",
        "--es", "config_json", cfg_json,
    ], timeout=10)

    # 拉起主界面以启动后台配网与数据服务
    run_cmd([adb_bin, "-s", target, "shell", "am", "start", "-n", f"{PKG}/.MainActivity"], timeout=10)

    dream_note = ""
    if args.mode == "dream":
        rc_d, _, _ = run_cmd([
            adb_bin, "-s", target, "shell", "settings", "put", "secure",
            "screensaver_components", f"{PKG}/.ZhaBaoDreamService",
        ], timeout=8)
        run_cmd([adb_bin, "-s", target, "shell", "settings", "put", "secure", "screensaver_enabled", "1"], timeout=8)
        dream_note = "已写入系统屏保组件（部分定制系统需在设备上双击屏幕确认启用）。" if rc_d == 0 else "请在设备上双击屏幕手动选中「渣宝屏保助手」为系统屏保。"

    device_ip = target.split(":")[0] if ":" in target and re.match(r"^\d+\.\d+\.\d+\.\d+", target) else ""
    emit({
        "ok": True,
        "target": target,
        "installed_apk": str(apk_path),
        "applied_config": cfg_payload,
        "dream_note": dream_note,
        "web_config_url": f"http://{device_ip}:8899" if device_ip else "http://<设备局域网IP>:8899",
        "fix_hint": "安装完成！请运行 verify 命令验收；验收通过后可关闭设备 ADB。",
    })


def http_json(url: str, method: str = "GET", payload: dict = None, timeout: int = 8) -> tuple:
    data = json.dumps(payload, ensure_ascii=False).encode("utf-8") if payload is not None else None
    headers = {"Content-Type": "application/json; charset=utf-8"} if data is not None else {}
    req = urllib.request.Request(url, data=data, headers=headers, method=method)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            raw = resp.read().decode("utf-8", "replace")
            return True, resp.status, json.loads(raw)
    except urllib.error.HTTPError as e:
        return False, e.code, e.read().decode("utf-8", "replace")
    except Exception as e:
        return False, 0, str(e)


def cmd_config_ha(args) -> None:
    url = f"http://{args.device_ip}:{args.port}/api/v1/config"
    entities = [e.strip() for e in args.entities.split(",") if e.strip()]
    ok, status, resp = http_json(url, "POST", {
        "ha_enabled": True,
        "ha_url": args.ha_url,
        "ha_token": args.ha_token,
        "ha_entities": entities,
    })
    if not ok:
        emit({
            "ok": False,
            "error": f"写入 HA 配置失败 (HTTP {status}): {resp}",
            "fix_hint": f"请确认设备已启动渣宝屏保助手，且本机可访问 http://{args.device_ip}:{args.port}/api/v1/health。",
        }, 1)
    emit({"ok": True, "device_ip": args.device_ip, "ha_entities_count": len(entities), "response": resp})


def cmd_push_card(args) -> None:
    if args.file:
        payload = json.loads(Path(args.file).read_text(encoding="utf-8"))
    elif args.json_str:
        payload = json.loads(args.json_str)
    else:
        emit({"ok": False, "error": "请通过 --file 或 --json-str 提供卡片 JSON", "fix_hint": "参考 API_PROTOCOL.md。"}, 1)
        return
    url = f"http://{args.device_ip}:{args.port}/api/v1/cards/{args.card_id}"
    ok, status, resp = http_json(url, "POST", payload)
    if not ok:
        emit({"ok": False, "error": f"推送卡片失败 (HTTP {status}): {resp}", "fix_hint": "请检查设备 IP 与端口是否连通。"}, 1)
    emit({"ok": True, "card_id": args.card_id, "response": resp})


def validate_layout(payload: dict) -> list:
    """防呆校验：拦截笨 AI 算错的越界或重叠格子坐标。"""
    errs = []
    cols = int(payload.get("grid_cols", 0) or 0)
    rows = int(payload.get("grid_rows", 0) or 0)
    slots = payload.get("slots") or []
    if slots and (cols <= 0 or rows <= 0):
        errs.append("定义了 slots 时，grid_cols 和 grid_rows 必须为正整数（1~12）。")
        return errs
    occupied = {}
    for idx, s in enumerate(slots):
        cid = s.get("card_id", f"slot_{idx}")
        c = int(s.get("col", 0))
        r = int(s.get("row", 0))
        cs = int(s.get("col_span", 1))
        rs = int(s.get("row_span", 1))
        if c < 0 or r < 0 or cs < 1 or rs < 1 or c + cs > cols or r + rs > rows:
            errs.append(f"卡片 {cid} 越界：({c},{r}) 跨度 ({cs}x{rs}) 超出网格 {cols}x{rows}。")
            continue
        for rr in range(r, r + rs):
            for cc in range(c, c + cs):
                if (cc, rr) in occupied:
                    errs.append(f"卡片 {cid} 与 {occupied[(cc, rr)]} 在格子 ({cc},{rr}) 重叠。")
                else:
                    occupied[(cc, rr)] = cid
    return errs


def cmd_set_layout(args) -> None:
    if args.file:
        payload = json.loads(Path(args.file).read_text(encoding="utf-8"))
    elif args.json_str:
        payload = json.loads(args.json_str)
    else:
        emit({"ok": False, "error": "请通过 --file 或 --json-str 提供布局 JSON", "fix_hint": "参考 AI_LAYOUT_GUIDE.md 模板。"}, 1)
        return

    errs = validate_layout(payload)
    if errs:
        emit({
            "ok": False,
            "error": "布局坐标校验失败",
            "details": errs,
            "fix_hint": "请修正上方越界或重叠的 col/row/col_span/row_span 后重试（详见 AI_LAYOUT_GUIDE.md）。",
        }, 1)

    if args.dry_run:
        emit({"ok": True, "dry_run": True, "validated_layout": payload, "fix_hint": "布局校验通过，去掉 --dry-run 即可下发到设备。"})

    url = f"http://{args.device_ip}:{args.port}/api/v1/layout"
    ok, status, resp = http_json(url, "POST", payload)
    if not ok:
        emit({"ok": False, "error": f"下发布局失败 (HTTP {status}): {resp}", "fix_hint": "请检查设备 IP 与端口是否连通。"}, 1)
    emit({"ok": True, "device_ip": args.device_ip, "response": resp, "fix_hint": "自定义布局已生效，设备屏幕将在 1 秒内重排。"})


def cmd_verify(args) -> None:
    health_url = f"http://{args.device_ip}:{args.port}/api/v1/health"
    ok, status, data = http_json(health_url, "GET", timeout=6)
    if not ok:
        emit({
            "ok": False,
            "http_port_ok": False,
            "error": f"无法访问设备健康检查接口：{health_url} ({data})",
            "fix_hint": "请确认：1) 设备与电脑在同一局域网；2) 设备上已打开一次「渣宝屏保助手」启动后台服务；3) 路由器未开启 AP 隔离。",
        }, 1)
    emit({
        "ok": bool(data.get("ok")),
        "http_port_ok": True,
        "health": data,
        "web_config_url": f"http://{args.device_ip}:{args.port}",
        "fix_hint": "验收通过！手机浏览器打开 web_config_url 即可随时调整模块与水电燃气余额。",
    })


def main() -> None:
    parser = argparse.ArgumentParser(description="渣宝屏保助手 For AI 安装与自检 CLI")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_doc = sub.add_parser("doctor", help="检测本机环境与 APK 状态")
    p_doc.add_argument("--json", action="store_true", help="输出 JSON（默认即为 JSON）")
    p_doc.set_defaults(func=cmd_doctor)

    p_probe = sub.add_parser("probe", help="通过 ADB 探测目标安卓屏幕/门禁")
    p_probe.add_argument("--target", required=True, help="设备局域网 IP 或 ADB 序列号")
    p_probe.add_argument("--json", action="store_true")
    p_probe.set_defaults(func=cmd_probe)

    p_inst = sub.add_parser("install", help="一键安装 APK 并静默写入配置")
    p_inst.add_argument("--target", required=True, help="设备 IP 或 ADB 序列号")
    p_inst.add_argument("--apk", default="", help="自定义 APK 路径（默认 dist/ZhaBaoScreenSaver.apk）")
    p_inst.add_argument("--city", default="长沙", help="所在城市")
    p_inst.add_argument("--theme", default="door", choices=["door", "light", "oled"], help="主题")
    p_inst.add_argument("--modules", default="utility,oil,gold,weather", help="开启模块列表")
    p_inst.add_argument("--mode", default="dream", choices=["dream", "activity", "overlay"], help="运行模式")
    p_inst.add_argument("--remote-image-url", default="", help="可选：远程拉图 URL")
    p_inst.add_argument("--json", action="store_true")
    p_inst.set_defaults(func=cmd_install)

    p_ha = sub.add_parser("config-ha", help="配置 Home Assistant 原生直连")
    p_ha.add_argument("--device-ip", required=True)
    p_ha.add_argument("--port", type=int, default=8899)
    p_ha.add_argument("--ha-url", required=True)
    p_ha.add_argument("--ha-token", required=True)
    p_ha.add_argument("--entities", required=True, help="逗号分隔的实体 ID")
    p_ha.add_argument("--json", action="store_true")
    p_ha.set_defaults(func=cmd_config_ha)

    p_push = sub.add_parser("push-card", help="通过开放卡片协议推送自定义卡片")
    p_push.add_argument("--device-ip", required=True)
    p_push.add_argument("--port", type=int, default=8899)
    p_push.add_argument("--card-id", required=True)
    p_push.add_argument("--file", default="")
    p_push.add_argument("--json-str", default="")
    p_push.add_argument("--json", action="store_true")
    p_push.set_defaults(func=cmd_push_card)

    p_lay = sub.add_parser("set-layout", help="下发 AI 生成的声明式网格布局（内置防重叠校验）")
    p_lay.add_argument("--device-ip", default="127.0.0.1")
    p_lay.add_argument("--port", type=int, default=8899)
    p_lay.add_argument("--file", default="")
    p_lay.add_argument("--json-str", default="")
    p_lay.add_argument("--dry-run", action="store_true", help="仅做坐标合法性校验，不发网络请求")
    p_lay.add_argument("--json", action="store_true")
    p_lay.set_defaults(func=cmd_set_layout)

    p_ver = sub.add_parser("verify", help="验收设备端服务与卡片状态")
    p_ver.add_argument("--device-ip", required=True)
    p_ver.add_argument("--port", type=int, default=8899)
    p_ver.add_argument("--json", action="store_true")
    p_ver.set_defaults(func=cmd_verify)

    args = parser.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
