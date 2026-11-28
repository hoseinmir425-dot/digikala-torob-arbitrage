#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
پروکسی سبک برای اجرا **داخل ایران** (کامپیوتر شخصی، سرور ایرانی، ...)
اپ استریم‌لیت (حتی روی Streamlit Cloud) از طریق این پروکسی به دیجی‌کالا/ترب وصل می‌شود.

ویژگی‌های امنیتی:
  - احراز با توکن (هدر X-App-Token) — حتماً از env عوضش کنید
  - فقط GET و فقط هاست‌های سفیدلیست‌شده (پیش‌فرض: api.digikala.com و api.torob.com)
  - ریدایرکت‌ها دنبال نمی‌شوند تا پروکسی باز به آدرس‌های دیگر تبدیل نشود

اجرا:
    BACKEND_TOKEN=my-secret HOST=0.0.0.0 PORT=8765 python proxy_ir.py

بدون وابستگی خارجی — فقط کتابخانه استاندارد پایتون.
"""
import json
import os
import secrets
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

ALLOWED_HOSTS = [
    h.strip().lower()
    for h in os.getenv("ALLOWED_HOSTS", "api.digikala.com,api.torob.com").split(",")
    if h.strip()
]
TOKEN = os.getenv("BACKEND_TOKEN") or secrets.token_urlsafe(16)
PORT = int(os.getenv("PORT", "8765"))
HOST = os.getenv("HOST", "127.0.0.1")
UPSTREAM_TIMEOUT = int(os.getenv("UPSTREAM_TIMEOUT", "15"))
# فقط برای تست/اتصال به سرویس محلی؛ در عملیات واقعی https اجباری است
ALLOW_INSECURE_HTTP = os.getenv("ALLOW_INSECURE_HTTP") == "1"
# مپ اختیاری هاست به مقصد دیگر (مثل «api.torob.com=127.0.0.1:8766»)
# سفیدلیست همچنان روی هاستِ درخواست‌شده اعمال می‌شود؛ فقط برای تست/انتقال سرور
UPSTREAM_MAP = {}
for _pair in os.getenv("UPSTREAM_MAP", "").split(","):
    if "=" in _pair:
        _k, _v = _pair.split("=", 1)
        UPSTREAM_MAP[_k.strip().lower()] = _v.strip()

UPSTREAM_HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                  "(KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36",
    "Accept": "application/json, text/plain, */*",
    "Accept-Language": "fa-IR,fa;q=0.9",
}


class NoRedirect(urllib.request.HTTPRedirectHandler):
    """ریدایرکت را دنبال نمی‌کند (جلوگیری از تبدیل شدن به پروکسی باز)"""
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


OPENER = urllib.request.build_opener(NoRedirect)


def fetch_upstream(url):
    """دریافت آدرس؛ خروجی: (status, raw_bytes, content_type)"""
    req = urllib.request.Request(url, headers=UPSTREAM_HEADERS)
    try:
        with OPENER.open(req, timeout=UPSTREAM_TIMEOUT) as resp:
            return resp.status, resp.read(), resp.headers.get("Content-Type", "")
    except urllib.error.HTTPError as e:
        ctype = e.headers.get("Content-Type", "") if e.headers else ""
        return e.code, e.read(), ctype
    except Exception as e:
        return 0, f"{type(e).__name__}: {e}".encode("utf-8"), ""


class Handler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def _send(self, code, obj):
        body = json.dumps(obj, ensure_ascii=False).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        # ۱) توکن
        if self.headers.get("X-App-Token") != TOKEN:
            self._send(403, {"ok": False, "error": "invalid or missing token"})
            return
        # ۲) فقط مسیر /fetch
        parsed = urllib.parse.urlparse(self.path)
        if parsed.path != "/fetch":
            self._send(404, {"ok": False, "error": "use /fetch?url=<encoded-url>"})
            return
        # ۳) سفیدلیست هاست
        qs = urllib.parse.parse_qs(parsed.query)
        target = (qs.get("url") or [""])[0]
        tp = urllib.parse.urlparse(target) if target else None
        allowed_scheme = (tp.scheme in ("http", "https")) if ALLOW_INSECURE_HTTP \
            else (tp.scheme == "https")
        if (tp is None or not allowed_scheme
                or (tp.hostname or "").lower() not in ALLOWED_HOSTS):
            self._send(403, {"ok": False,
                             "error": f"host not allowed: {tp.hostname if tp else '?'}"})
            return
        # ۴) دریافت از مقصد (با احتساب مپ تست اگر تنظیم شده باشد)
        mapped = UPSTREAM_MAP.get((tp.hostname or "").lower())
        if mapped:
            final = mapped if "://" in mapped else f"http://{mapped}"
            final = final.rstrip("/") + tp.path + ("?" + tp.query if tp.query else "")
        else:
            final = target
        status, raw, ctype = fetch_upstream(final)
        if status == 0:
            self._send(502, {"ok": False, "error": "upstream failed: "
                             + raw.decode("utf-8", "replace")[:300]})
            return
        if "json" in (ctype or "").lower():
            try:
                data = json.loads(raw.decode("utf-8"))
                self._send(200, {"ok": True, "upstream_status": status,
                                 "json": True, "data": data})
                return
            except ValueError:
                pass  # ادعا می‌کرد JSON است ولی نبود → به‌صورت متن برگردان
        self._send(200, {"ok": True, "upstream_status": status, "json": False,
                         "text": raw.decode("utf-8", "replace")[:500]})

    def do_POST(self):
        self._send(405, {"ok": False, "error": "GET only"})

    def log_message(self, fmt, *args):
        sys.stdout.write("[%s] %s\n" % (time.strftime("%H:%M:%S"), fmt % args))
        sys.stdout.flush()


if __name__ == "__main__":
    print(f"✔ proxy listening on http://{HOST}:{PORT}")
    print(f"✔ allowed hosts: {', '.join(ALLOWED_HOSTS)}")
    if os.getenv("BACKEND_TOKEN"):
        print("✔ token loaded from BACKEND_TOKEN env")
    else:
        print("⚠ BACKEND_TOKEN تنظیم نشده — توکن موقت این اجرا:", TOKEN)
        print("  برای اجرای پایدار حتماً:  export BACKEND_TOKEN=<یک مقدار ثابت مخفی>")
    try:
        ThreadingHTTPServer((HOST, PORT), Handler).serve_forever()
    except KeyboardInterrupt:
        print("bye")
