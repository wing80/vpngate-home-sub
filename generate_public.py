#!/usr/bin/env python3
"""Generate a public VPN Gate JP/KR home-exit subscription (Mihomo/Karing YAML).

Contains only public volunteer nodes, no personal credentials.
Chain it behind your own front proxy in the client (e.g. Karing 前置代理).
Node parsing approach adapted from chuao97/vpngate-home-exit (MIT).
"""
import base64
import csv
import io
import re
import sys
import urllib.request

import yaml

SOURCES = [
    "https://www.vpngate.net/api/iphone/",
    "https://cdn.jsdelivr.net/gh/GeorgeXie2333/vpngate-list-mirror@latest/data/vpngate.csv",
]
COUNTRIES = {"JP": "日本", "KR": "韩国"}
MAX_PER_COUNTRY = 20
TEST_URL = "https://www.gstatic.com/generate_204"


def fetch_rows():
    last_err = None
    for url in SOURCES:
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "vpngate-home-sub"})
            text = urllib.request.urlopen(req, timeout=60).read().decode("utf-8", "replace")
            lines = [l for l in text.splitlines() if not l.startswith("*")]
            rows = list(csv.DictReader(io.StringIO("\n".join(lines))))
            if len(rows) > 10:
                print(f"source ok: {url} rows={len(rows)}")
                return rows
        except Exception as e:  # noqa: BLE001
            last_err = e
            print(f"source failed: {url} {e}", file=sys.stderr)
    raise SystemExit(f"all sources failed: {last_err}")


def parse_openvpn(row):
    try:
        cfg = base64.b64decode(row["OpenVPN_ConfigData_Base64"]).decode(errors="replace")
    except Exception:
        return None
    if not re.search(r"^proto\s+tcp\b", cfg, re.M):
        return None
    remote = re.search(r"^remote\s+(\S+)\s+(\d+)", cfg, re.M)
    ca = re.search(r"<ca>\s*(.*?)\s*</ca>", cfg, re.S)
    if not remote or not ca:
        return None
    cipher_m = re.search(r"^cipher\s+(\S+)", cfg, re.M)
    auth_m = re.search(r"^auth\s+(\S+)", cfg, re.M)
    cipher = cipher_m.group(1) if cipher_m else "AES-128-CBC"
    return {
        "type": "openvpn",
        "server": row["IP"],
        "port": int(remote.group(2)),
        "proto": "tcp",
        "udp": False,
        "username": "vpn",
        "password": "vpn",
        "cipher": cipher,
        "data-ciphers": [cipher],
        "data-ciphers-fallback": cipher,
        "auth": auth_m.group(1) if auth_m else "SHA1",
        "comp-lzo": "no",
        "ca": ca.group(1).strip() + "\n",
    }


def main(out="home.yaml"):
    rows = fetch_rows()
    by_cc = {cc: [] for cc in COUNTRIES}
    for row in rows:
        cc = (row.get("CountryShort") or "").upper()
        if cc not in by_cc:
            continue
        proxy = parse_openvpn(row)
        if proxy is None:
            continue
        by_cc[cc].append({
            "host": row.get("#HostName", "node"),
            "speed": int(row.get("Speed") or 0),
            "score": int(row.get("Score") or 0),
            "proxy": proxy,
        })
    proxies, names_by_cc = [], {}
    for cc, items in by_cc.items():
        items.sort(key=lambda x: (-x["speed"], -x["score"]))
        items = items[:MAX_PER_COUNTRY]
        if len(items) < 2:
            continue
        names = []
        for i, item in enumerate(items, 1):
            name = f"{cc}-{i:02d}-{item['host']}-{item['proxy']['port']}"
            names.append(name)
            proxies.append({"name": name, **item["proxy"]})
        names_by_cc[cc] = names
    if not names_by_cc:
        raise SystemExit("no usable home nodes")
    all_names = [p["name"] for p in proxies]
    groups = [
        {"name": "安全最快-自动", "type": "url-test", "proxies": all_names,
         "url": TEST_URL, "interval": 900, "tolerance": 50, "lazy": True, "hidden": True},
        {"name": "安全最快", "type": "select", "proxies": ["安全最快-自动"] + all_names},
    ]
    country_groups = []
    for cc, names in names_by_cc.items():
        label = COUNTRIES[cc]
        groups.append({"name": f"{label}最快-自动", "type": "url-test", "proxies": names,
                       "url": TEST_URL, "interval": 600, "tolerance": 50, "hidden": True})
        groups.append({"name": f"{label}最快", "type": "select",
                       "proxies": [f"{label}最快-自动"] + names})
        country_groups.append(f"{label}最快")
    groups.append({"name": "节点选择", "type": "select",
                   "proxies": country_groups + ["安全最快"] + all_names})
    config = {
        "mixed-port": 7890,
        "allow-lan": False,
        "mode": "rule",
        "log-level": "info",
        "ipv6": False,
        "proxies": proxies,
        "proxy-groups": groups,
        "rules": ["GEOIP,LAN,DIRECT,no-resolve", "GEOSITE,cn,DIRECT",
                  "GEOIP,CN,DIRECT", "MATCH,节点选择"],
    }
    with open(out, "w", encoding="utf-8") as f:
        f.write("# VPN Gate 日韩家宽出口（公开志愿者节点，无个人凭据）\n")
        f.write("# 在客户端里用前置代理串联：你的机场节点 -> 本订阅家宽出口\n")
        yaml.safe_dump(config, f, allow_unicode=True, sort_keys=False, width=1000000)
    print({cc: len(v) for cc, v in names_by_cc.items()}, "wrote", out)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "home.yaml")
