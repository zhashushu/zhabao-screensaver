#!/usr/bin/env python3
"""
渣宝屏保助手 · NAS 7×24 零依赖推送模板脚本（纯 Python 3 标准库）

适用环境：
  - L2（只有 NAS）：仅配置 ZHB_DEVICE_IP，定时推送 NAS 健康卡片（负载/磁盘/运行状态）
  - L4（NAS + HA）：额外配置 ZHB_HA_URL 与 ZHB_HA_TOKEN，自动聚合 HA 低电量雷达与耗材滤芯卡片

快速测试（不发网络）：
  python3 tools/nas_pusher_example.py --dry-run

单次推送（配合群晖任务计划 / Cron 推荐）：
  ZHB_DEVICE_IP="192.168.1.50" python3 tools/nas_pusher_example.py --once

L4 聚合 HA 单次推送：
  ZHB_DEVICE_IP="192.168.1.50" ZHB_HA_URL="http://192.168.1.10:8123" ZHB_HA_TOKEN="xxx" \
    python3 tools/nas_pusher_example.py --once
"""

import argparse
import json
import os
import shutil
import socket
import sys
import time
import urllib.error
import urllib.request


def http_json(url: str, method: str = "GET", payload: dict = None, headers: dict = None, timeout: int = 10):
    req_headers = {"Accept": "application/json"}
    if headers:
        req_headers.update(headers)
    data = None
    if payload is not None:
        data = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        req_headers["Content-Type"] = "application/json; charset=utf-8"
    req = urllib.request.Request(url, data=data, headers=req_headers, method=method)
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        raw = resp.read().decode("utf-8", errors="ignore").strip()
        return resp.status, (json.loads(raw) if raw else {})


def build_nas_health_card(disk_path: str = "/", ttl_sec: int = 1800) -> dict:
    """采集本机/NAS 磁盘余量与平均负载，无需任何第三方库。"""
    hostname = socket.gethostname()
    items = []

    try:
        usage = shutil.disk_usage(disk_path)
        used_pct = round(usage.used / usage.total * 100) if usage.total else 0
        free_gb = usage.free / (1024 ** 3)
        lvl = "crit" if used_pct >= 90 else ("warn" if used_pct >= 80 else "ok")
        items.append({
            "type": "progress",
            "label": f"存储池 ({disk_path})",
            "value": f"余 {free_gb:.0f} GB ({100 - used_pct}%)",
            "percent": max(0, min(100, 100 - used_pct)),
            "level": lvl,
        })
    except OSError:
        items.append({"type": "kv", "label": "存储检测", "value": "路径不可读", "level": "muted"})

    if hasattr(os, "getloadavg"):
        try:
            l1, l5, _ = os.getloadavg()
            cores = os.cpu_count() or 1
            lvl = "crit" if l1 > cores * 1.5 else ("warn" if l1 > cores * 0.9 else "ok")
            items.append({
                "type": "kv",
                "label": "CPU 负载 (1m/5m)",
                "value": f"{l1:.2f} / {l5:.2f}",
                "level": lvl,
            })
        except OSError:
            pass

    items.append({
        "type": "kv",
        "label": "推送节点",
        "value": f"{hostname} · 在线",
        "level": "ok",
    })

    return {
        "title": "NAS 运行状态",
        "subtitle": time.strftime("%H:%M 更新"),
        "priority": 40,
        "ttl_sec": ttl_sec,
        "items": items,
    }


def _to_float(val):
    try:
        return float(val)
    except (TypeError, ValueError):
        return None


def build_ha_cards(ha_url: str, ha_token: str, ttl_sec: int = 1800) -> dict:
    """自动拉取 HA /api/states，输出低电量雷达卡与耗材滤芯卡。"""
    url = ha_url.rstrip("/") + "/api/states"
    _, states = http_json(url, headers={"Authorization": f"Bearer {ha_token}"}, timeout=12)

    batteries = []
    consumables = []

    for s in states:
        eid = str(s.get("entity_id", ""))
        attrs = s.get("attributes") or {}
        name = str(attrs.get("friendly_name") or eid).strip()[:16]
        val = _to_float(s.get("state"))
        if val is None:
            continue
        low_id = eid.lower()
        unit = str(attrs.get("unit_of_measurement", ""))

        # 低电量类传感器（百分比）
        if ("battery" in low_id or attrs.get("device_class") == "battery") and (unit == "%" or 0 <= val <= 100):
            batteries.append((val, name))
        # 滤芯与扫地机耗材类（百分比）
        elif any(k in low_id for k in ("filter_life", "filter_left", "brush_left", "sensor_dirty")) and 0 <= val <= 100:
            consumables.append((val, name))

    cards = {}
    now_label = time.strftime("%H:%M HA同步")

    if batteries:
        batteries.sort(key=lambda x: x[0])
        bat_items = []
        for pct, name in batteries[:5]:
            ipct = int(round(pct))
            lvl = "crit" if ipct <= 20 else ("warn" if ipct <= 45 else "ok")
            bat_items.append({
                "type": "progress",
                "label": name,
                "value": f"{ipct}%",
                "percent": max(0, min(100, ipct)),
                "level": lvl,
            })
        cards["ha_battery_radar"] = {
            "title": "设备电量雷达",
            "subtitle": f"低电置顶 · 共 {len(batteries)} 台",
            "priority": 20,
            "ttl_sec": ttl_sec,
            "items": bat_items,
        }

    if consumables:
        consumables.sort(key=lambda x: x[0])
        con_items = []
        for pct, name in consumables[:5]:
            ipct = int(round(pct))
            lvl = "crit" if ipct <= 10 else ("warn" if ipct <= 25 else "ok")
            con_items.append({
                "type": "progress",
                "label": name,
                "value": f"{ipct}%",
                "percent": max(0, min(100, ipct)),
                "level": lvl,
            })
        cards["ha_consumables"] = {
            "title": "全屋耗材与滤芯",
            "subtitle": now_label,
            "priority": 25,
            "ttl_sec": ttl_sec,
            "items": con_items,
        }

    return cards


def push_card(device_ip: str, port: int, card_id: str, card_payload: dict):
    url = f"http://{device_ip}:{port}/api/v1/cards/{card_id}"
    status, resp = http_json(url, method="POST", payload=card_payload, timeout=10)
    return status, resp


def run_once(args) -> int:
    cards = {"nas_health": build_nas_health_card(args.disk_path, args.ttl_sec)}

    if args.ha_url and args.ha_token:
        try:
            ha_cards = build_ha_cards(args.ha_url, args.ha_token, args.ttl_sec)
            cards.update(ha_cards)
        except Exception as e:
            print(f"[WARN] 拉取 Home Assistant 失败（不影响 NAS 卡片推送）: {e}", file=sys.stderr)

    if args.dry_run:
        print(json.dumps(cards, ensure_ascii=False, indent=2))
        return 0

    if not args.device_ip:
        print("[ERROR] 请通过 --device-ip 或环境变量 ZHB_DEVICE_IP 指定安卓屏幕局域网 IP", file=sys.stderr)
        return 2

    errors = 0
    for cid, payload in cards.items():
        try:
            status, resp = push_card(args.device_ip, args.port, cid, payload)
            print(f"[{time.strftime('%H:%M:%S')}] pushed card={cid} status={status} ok={resp.get('ok', status == 200)}")
        except urllib.error.URLError as e:
            errors += 1
            print(f"[ERROR] 推送卡片 {cid} 到 {args.device_ip}:{args.port} 失败: {e}", file=sys.stderr)
    return 1 if errors else 0


def main():
    parser = argparse.ArgumentParser(description="渣宝屏保助手 NAS 零依赖卡片推送模板")
    parser.add_argument("--device-ip", default=os.environ.get("ZHB_DEVICE_IP", ""), help="安卓屏幕局域网 IP")
    parser.add_argument("--port", type=int, default=int(os.environ.get("ZHB_DEVICE_PORT", "8899")), help="屏幕监听端口，默认 8899")
    parser.add_argument("--disk-path", default=os.environ.get("ZHB_DISK_PATH", "/"), help="NAS 要监控的存储路径，如 /volume1")
    parser.add_argument("--ha-url", default=os.environ.get("ZHB_HA_URL", ""), help="可选：Home Assistant 地址，如 http://192.168.1.10:8123")
    parser.add_argument("--ha-token", default=os.environ.get("ZHB_HA_TOKEN", ""), help="可选：Home Assistant 长期访问令牌")
    parser.add_argument("--ttl-sec", type=int, default=int(os.environ.get("ZHB_TTL_SEC", "1800")), help="卡片过期秒数，默认 1800")
    parser.add_argument("--interval-sec", type=int, default=int(os.environ.get("ZHB_INTERVAL_SEC", "300")), help="循环推送间隔秒数，默认 300")
    parser.add_argument("--once", action="store_true", help="仅推送一次后退出（推荐用于群晖计划任务 / Cron）")
    parser.add_argument("--dry-run", action="store_true", help="本地预览生成 JSON，不发送网络请求")
    args = parser.parse_args()

    if args.once or args.dry_run:
        return run_once(args)

    print(f"启动常驻推送循环：target={args.device_ip}:{args.port} interval={args.interval_sec}s")
    while True:
        run_once(args)
        time.sleep(max(30, args.interval_sec))


if __name__ == "__main__":
    sys.exit(main())
