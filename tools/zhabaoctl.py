#!/usr/bin/env python3
"""渣宝屏保助手（ZhaBao ScreenSaver）For AI 零依赖安装与自检 CLI。

专为豆包 / WorkBuddy / Cursor / Antigravity 等 AI 执行设计：
- 纯 Python 3 标准库，Windows / macOS / Linux / NAS 通用
- 全子命令输出结构化 JSON，失败必带中文 fix_hint 自愈提示
"""

import argparse
import concurrent.futures
import json
import os
import platform
import re
import shutil
import socket
import subprocess
import sys
import threading
import time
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


def find_adb() -> str:
    """查找 adb：优先 PATH，再补查各平台常见安装位置。"""
    found = shutil.which("adb")
    if found:
        return found
    home = Path.home()
    system = platform.system()
    if system == "Darwin":
        candidates = [
            "/opt/homebrew/bin/adb",
            "/usr/local/bin/adb",
            str(home / "Library" / "Android" / "sdk" / "platform-tools" / "adb"),
        ]
    elif system == "Windows":
        local = os.environ.get("LOCALAPPDATA", str(home / "AppData" / "Local"))
        candidates = [
            r"C:\platform-tools\adb.exe",
            str(Path(local) / "Android" / "Sdk" / "platform-tools" / "adb.exe"),
        ]
    else:
        candidates = [
            "/usr/bin/adb",
            "/usr/local/bin/adb",
            str(home / "Android" / "Sdk" / "platform-tools" / "adb"),
        ]
    for c in candidates:
        if os.path.isfile(c) and os.access(c, os.X_OK):
            return c
    return ""


def adb_install_command(system: str) -> str:
    if system == "Darwin":
        return "brew install android-platform-tools"
    if system == "Windows":
        return "winget install Google.PlatformTools"
    return "sudo apt install adb"


def _normalize_devices(devices: list) -> list:
    for d in devices:
        state = d.get("state", "")
        if state == "device":
            d["usable"] = True
            d["status"] = "可直接使用"
            d["hint"] = ""
        elif state == "unauthorized":
            d["usable"] = False
            d["status"] = "未授权"
            d["hint"] = "请查看设备屏幕，在「允许 USB 调试吗？」弹窗勾选「始终允许」并点击允许，然后重跑 discover。"
        elif state == "offline":
            d["usable"] = False
            d["status"] = "离线"
            d["hint"] = "设备处于离线状态，请重新插拔 USB 或重新执行 adb connect <目标> 后重试。"
        elif state == "no" and "permissions" in d.get("details", ""):
            d["usable"] = False
            d["status"] = "无权限"
            d["hint"] = "Linux 请配置 udev 规则或使用 sudo；Windows 请安装厂商 USB 驱动。"
        else:
            d["usable"] = False
            d["status"] = state or "未知状态"
            d["hint"] = f"设备当前状态为 {state or 'unknown'}，请按 docs/DEVICE_CONNECT_GUIDE.md 第 3 步排查。"
    return devices


def _adb_list_devices(adb_bin: str) -> tuple:
    rc, out, err = run_cmd([adb_bin, "devices", "-l"], timeout=8)
    if rc != 0 and not out:
        return [], (err or "adb devices 执行失败")
    devices = []
    for line in out.splitlines():
        s = line.strip()
        if not s or s.startswith("List of devices") or s.startswith("*"):
            continue
        parts = s.split()
        if len(parts) < 2:
            continue
        serial, state = parts[0], parts[1]
        # `no permissions` 会被拆成两个 token，这里还原状态
        if state == "no" and len(parts) >= 3 and parts[2] == "permissions":
            state, details = "no permissions", " ".join(parts[3:])
        else:
            details = " ".join(parts[2:])
        devices.append({"serial": serial, "state": state, "details": details})
    return _normalize_devices(devices), ""


def _is_rfc1918(ip: str) -> bool:
    parts = ip.split(".")
    if len(parts) != 4 or not all(p.isdigit() and 0 <= int(p) <= 255 for p in parts):
        return False
    a, b = int(parts[0]), int(parts[1])
    return a == 10 or (a == 172 and 16 <= b <= 31) or (a == 192 and b == 168)


def _get_lan_subnets() -> tuple:
    """返回 (本机局域网 IP 列表, 同网段 /24 前缀列表)，只收 RFC1918 私网地址。"""
    system = platform.system()
    own_ips = []
    if system == "Linux":
        rc, out, _ = run_cmd(["ip", "-4", "-o", "addr", "show"], timeout=4)
        skip_ifaces = ("lo", "docker", "br-", "veth", "wg", "tun", "tailscale", "virbr")
        if rc == 0 and out:
            for line in out.splitlines():
                parts = line.split()
                if len(parts) < 2:
                    continue
                iface = parts[1].rstrip(":")
                if iface.startswith(skip_ifaces):
                    continue
                m = re.search(r"\binet\s+(\d+\.\d+\.\d+\.\d+)/", line)
                if m and _is_rfc1918(m.group(1)):
                    own_ips.append(m.group(1))
        else:
            rc, out, _ = run_cmd(["ifconfig"], timeout=4)
            own_ips.extend(_parse_ifconfig_ips(out))
    elif system == "Windows":
        rc, out, _ = run_cmd(["ipconfig"], timeout=4)
        for m in re.finditer(r"(\d{1,3}(?:\.\d{1,3}){3})", out):
            ip = m.group(1)
            if _is_rfc1918(ip):
                own_ips.append(ip)
    else:
        rc, out, _ = run_cmd(["ifconfig"], timeout=4)
        own_ips.extend(_parse_ifconfig_ips(out))
    own_ips = sorted(set(own_ips))
    subnets = sorted({".".join(ip.split(".")[:3]) + ".0/24" for ip in own_ips})
    return own_ips, subnets


def _parse_ifconfig_ips(out: str) -> list:
    """解析 macOS / BSD ifconfig 输出，跳过回环与 VPN / 虚拟网卡。"""
    skip_ifaces = ("lo", "utun", "awdl", "llw", "bridge", "vmnet", "ap1", "gif", "stf", "anpi")
    ips = []
    current_iface = ""
    for line in out.splitlines():
        if line and not line[0].isspace() and ":" in line:
            current_iface = line.split(":", 1)[0].strip()
            continue
        if current_iface.startswith(skip_ifaces):
            continue
        m = re.search(r"^\s*inet\s+(\d+\.\d+\.\d+\.\d+)\b", line)
        if m and _is_rfc1918(m.group(1)):
            ips.append(m.group(1))
    return ips


def _get_arp_hosts() -> list:
    rc, out, _ = run_cmd(["arp", "-a"], timeout=4)
    if rc != 0 or not out:
        return []
    hosts = []
    for m in re.finditer(r"\b(\d{1,3}(?:\.\d{1,3}){3})\b", out):
        ip = m.group(1)
        if _is_rfc1918(ip) and not ip.endswith(".255") and ip not in hosts:
            hosts.append(ip)
    return hosts


def _tcp_port_open(host: str, port: int, timeout: float = 0.35) -> bool:
    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    sock.settimeout(timeout)
    try:
        return sock.connect_ex((host, port)) == 0
    except Exception:
        return False
    finally:
        try:
            sock.close()
        except Exception:
            pass


def _build_scan_candidates(own_ips: list, arp_hosts: list, subnets: list) -> list:
    own = set(own_ips)
    subnet_prefixes = {".".join(s.split(".")[:3]) for s in subnets}
    cands = []
    seen = set()

    def add(ip: str, only_if_lan: bool = True) -> None:
        if not ip or ip in own or ip in seen:
            return
        if only_if_lan and not _is_rfc1918(ip):
            return
        seen.add(ip)
        cands.append(ip)

    # 1. 优先探测 ARP 表中已有邻居（同网段）
    for ip in arp_hosts:
        if ".".join(ip.split(".")[:3]) in subnet_prefixes:
            add(ip)
    # 2. 常见网关地址
    for sub in subnets:
        prefix = ".".join(sub.split(".")[:3])
        add(f"{prefix}.1")
        add(f"{prefix}.254")
    # 3. 对主网段做整段 /24 并发盲扫（最多 256 个地址，控制总耗时）
    for sub in subnets:
        prefix = ".".join(sub.split(".")[:3])
        for last in range(1, 255):
            if len(cands) >= 260:
                break
            add(f"{prefix}.{last}")
        if len(cands) >= 260:
            break
    return cands


def _capture_with_timeout(args: list, timeout: float) -> str:
    try:
        proc = subprocess.Popen(
            args, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, errors="replace"
        )
    except Exception:
        return ""
    try:
        out, _ = proc.communicate(timeout=timeout)
    except subprocess.TimeoutExpired:
        proc.kill()
        try:
            out, _ = proc.communicate(timeout=1)
        except Exception:
            out = ""
    return out or ""


def _probe_mdns(timeout_budget: float = 2.8) -> dict:
    """尽力探测无线调试 mDNS 服务（仅 macOS 用 dns-sd 轻量尝试，超时立即放弃）。"""
    result = {"attempted": False, "services": [], "note": ""}
    if platform.system() != "Darwin" or not shutil.which("dns-sd"):
        result["note"] = "当前平台未启用 dns-sd 轻量探测（不影响 5555 端口盲扫）。"
        return result
    result["attempted"] = True
    t0 = time.time()
    out = _capture_with_timeout(["dns-sd", "-B", "_adb-tls-connect._tcp", "local."], timeout=1.4)
    instances = []
    for line in out.splitlines():
        if " Add " not in line and not line.strip().startswith("Add"):
            continue
        parts = line.split()
        if not parts:
            continue
        tail = parts[-1]
        if tail.endswith("_adb-tls-connect._tcp") and tail not in instances:
            instances.append(tail)
    if instances:
        remaining = max(0.6, timeout_budget - (time.time() - t0))
        out2 = _capture_with_timeout(
            ["dns-sd", "-L", instances[0], "_adb-tls-connect._tcp", "local."], timeout=min(1.3, remaining)
        )
        m = re.search(r"can be reached at\s+([^\s:]+):(\d+)", out2)
        if m:
            host, port = m.group(1).rstrip("."), m.group(2)
            resolved = host
            try:
                resolved = socket.gethostbyname(host)
            except Exception:
                pass
            result["services"].append({"instance": instances[0], "host": resolved, "port": int(port)})
        else:
            result["services"].append({"instance": instances[0], "host": "", "port": 0})
    result["note"] = (
        "已通过 dns-sd 发现无线调试服务，可优先用 adb pair / adb connect 直连。"
        if result["services"]
        else "dns-sd 轻量探测未发现无线调试广播（多数设备需在设置里打开「无线调试」才广播）。"
    )
    return result


def cmd_discover(args) -> None:
    t0 = time.time()
    system = platform.system()
    adb_bin = find_adb()
    install_cmd = adb_install_command(system)

    devices = []
    adb_error = ""
    if adb_bin:
        devices, adb_error = _adb_list_devices(adb_bin)

    own_ips, subnets = _get_lan_subnets()
    arp_hosts = _get_arp_hosts()
    candidates = _build_scan_candidates(own_ips, arp_hosts, subnets)

    open_hosts = []
    scan_note = ""
    mdns_result = {"attempted": False, "services": [], "note": ""}

    if candidates:
        mdns_box = {}

        def run_mdns() -> None:
            mdns_box["res"] = _probe_mdns()

        mdns_thread = threading.Thread(target=run_mdns, daemon=True)
        mdns_thread.start()

        with concurrent.futures.ThreadPoolExecutor(max_workers=64) as pool:
            futures = {pool.submit(_tcp_port_open, ip, 5555, 0.35): ip for ip in candidates}
            for fut in concurrent.futures.as_completed(futures):
                ip = futures[fut]
                try:
                    if fut.result():
                        open_hosts.append(ip)
                except Exception:
                    pass
        open_hosts.sort(key=lambda ip: tuple(int(x) for x in ip.split(".")))
        mdns_thread.join(timeout=1.0)
        if "res" in mdns_box:
            mdns_result = mdns_box["res"]
        elif mdns_thread.is_alive():
            mdns_result = {"attempted": True, "services": [], "note": "mDNS 轻量探测超时已放弃，不阻塞主流程。"}
    else:
        scan_note = "未检测到 RFC1918 局域网地址（可能未连接路由器 Wi-Fi 或处于隔离网络）。"

    auto_connects = []
    usable = [d for d in devices if d.get("state") == "device"]
    if adb_bin and not usable and open_hosts:
        for host in open_hosts[:2]:
            target = f"{host}:5555"
            rc, out, err = run_cmd([adb_bin, "connect", target], timeout=2)
            combined = f"{out} {err}".lower()
            ok_conn = rc == 0 and "connected to" in combined and "unable" not in combined and "failed" not in combined
            auto_connects.append({"target": target, "ok": ok_conn, "output": (out or err).strip()})
        devices, _ = _adb_list_devices(adb_bin)
        usable = [d for d in devices if d.get("state") == "device"]

    if usable:
        target = usable[0]["serial"]
        next_action = {
            "action": "probe",
            "target": target,
            "command": f"python3 tools/zhabaoctl.py probe --target {target} --json",
            "message": f"已发现可直接使用的 ADB 设备 {target}，无需再问设备形态，直接执行 probe 探测硬件并进入安装流程。",
        }
    elif open_hosts:
        target = f"{open_hosts[0]}:5555"
        if not adb_bin:
            next_action = {
                "action": "install_adb_then_probe",
                "install_command": install_cmd,
                "command": f"adb connect {target} && python3 tools/zhabaoctl.py probe --target {target} --json",
                "message": f"局域网扫到 {target} 开放 5555 端口但本机未装 adb。先执行 install_command 安装 adb，再 adb connect 并 probe。",
            }
        else:
            next_action = {
                "action": "adb_connect_then_probe",
                "target": target,
                "command": f"adb connect {target} && python3 tools/zhabaoctl.py probe --target {target} --json",
                "message": f"扫到 5555 端口开放主机 {target}，但尚未通过 ADB 握手（可能需要在设备屏幕上点允许调试，或该端口并非安卓设备）。请先执行 command；若失败请查 docs/DEVICE_CONNECT_GUIDE.md 第 3 步。",
            }
    else:
        if not adb_bin:
            next_action = {
                "action": "install_adb_and_read_guide",
                "install_command": install_cmd,
                "command": f"{install_cmd} && python3 tools/zhabaoctl.py discover --json",
                "guide": "docs/DEVICE_CONNECT_GUIDE.md",
                "section": "第 2 步：2 问分流决策树",
                "message": "本机未安装 adb 且未发现可用设备。请先执行 install_command 安装 adb，同时按 docs/DEVICE_CONNECT_GUIDE.md 向用户问 2 个选择题（设备形态 / 是否同网段），锁死最快连机路线；若厂商锁死开不了 ADB，直接走免 ADB 退路。",
            }
        else:
            next_action = {
                "action": "read_connect_guide",
                "guide": "docs/DEVICE_CONNECT_GUIDE.md",
                "section": "第 2 步：2 问分流决策树",
                "command": "python3 tools/zhabaoctl.py discover --json  # 用户开启 USB/无线调试后重跑",
                "message": "未发现可直接使用的 ADB 设备。请立即打开 docs/DEVICE_CONNECT_GUIDE.md，按「第 1 步 2 个选择题」3 秒分流：有 USB 口/旧手机平板走 USB 直连；墙上嵌入式门禁走同网段无线 ADB；电视/盒子走 5555 盲扫；实在开不了 ADB 走免 ADB 网页下载退路。",
            }

    hints = []
    if not adb_bin:
        hints.append(f"未检测到 adb，可执行：{install_cmd}")
    if adb_error:
        hints.append(f"adb devices 异常：{adb_error}")
    if scan_note:
        hints.append(scan_note)
    if usable:
        hints.append(f"发现可用设备：{usable[0]['serial']}")
    elif open_hosts:
        hints.append(f"局域网 5555 端口开放：{', '.join(open_hosts[:5])}")
    elif candidates:
        hints.append(f"已盲扫 {len(candidates)} 个局域网地址，未发现 5555 开放主机。")

    elapsed_ms = int((time.time() - t0) * 1000)
    emit({
        "ok": True,
        "platform": system,
        "elapsed_ms": elapsed_ms,
        "adb": {
            "installed": bool(adb_bin),
            "path": adb_bin,
            "install_command": "" if adb_bin else install_cmd,
        },
        "existing_devices": devices,
        "lan_scan": {
            "local_ips": own_ips,
            "subnets": subnets,
            "arp_hosts_count": len(arp_hosts),
            "scanned_hosts": len(candidates),
            "port": 5555,
            "open_5555_hosts": open_hosts,
            "auto_connect_attempts": auto_connects,
            "note": scan_note,
        },
        "mdns": mdns_result,
        "next_action": next_action,
        "fix_hint": "；".join(hints) if hints else "未发现现成设备，请按 next_action 打开连机指南继续。",
    })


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

    p_disc = sub.add_parser("discover", help="自动寻机：检查 adb、USB 设备、局域网 5555 盲扫与 mDNS 无线调试")
    p_disc.add_argument("--json", action="store_true", help="输出 JSON（默认即为 JSON，供 AI 机读）")
    p_disc.set_defaults(func=cmd_discover)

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
