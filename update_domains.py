import os, json, base64, requests
from urllib.parse import urlparse
from Crypto.Cipher import AES
from Crypto.Util.Padding import pad, unpad
from Crypto.Random import get_random_bytes

ENC_FILE = "config.enc"
KEY = os.environ["CONFIG_KEY"].encode("utf-8")
HEADERS = {"User-Agent": "Mozilla/5.0 (Linux; Android 13) AppleWebKit/537.36 Chrome/124.0 Mobile Safari/537.36"}

DEFAULT_CONFIG = {
    "revision": 1,
    "catalog_base_url": "https://laroza.now",
    "live_api_base_url": "https://def90.ycnapi.com",
    "server_order": ["film77", "uqload", "vidoba", "streamwish", "mixdrop", "filemoon", "vidmoly", "doodstream"],
    "aliases": {
        "film77.xyz": "rty1.film77.xyz", "a.film77.xyz": "rty1.film77.xyz",
        "uqload.com": "uqload.vc", "uqload.to": "uqload.vc",
        "mixdrop.co": "mixdrop.top", "vidtube.one": "down.vidtube.one"
    },
    "extractors": {
        "film77": {
            "domains": ["rty1.film77.xyz"], "unpack": True,
            "headers": {"User-Agent": HEADERS["User-Agent"], "Referer": "@page"},
            "media_headers": {"Referer": "@page", "Origin": "@origin"},
            "regex": [r"(?:file|src|sources)\s*[:=]\s*[\"']([^\"']+\.(?:m3u8|mp4)[^\"']*)"]
        },
        "uqload": {
            "domains": ["uqload.vc"], "unpack": False,
            "headers": {"User-Agent": HEADERS["User-Agent"], "Referer": "@page"},
            "media_headers": {"Referer": "@page", "Origin": "@origin"},
            "regex": [r"sources:\s*\[\s*[\"']([^\"']+\.mp4)"]
        },
        "vidoba": {
            "domains": ["vidoba.org", "forafile.com"], "unpack": True,
            "headers": {"Referer": "@page"}, "media_headers": {"Referer": "@page", "Origin": "@origin"},
            "regex": [r"(?:file|src|sources)\s*[:=]\s*[\"']([^\"']+\.(?:m3u8|mp4)[^\"']*)"]
        },
        "streamwish": {
            "domains": ["streamwish.to", "streamwish.fun", "hlswish.com"], "unpack": True,
            "headers": {"Referer": "@page"}, "media_headers": {"Referer": "@page", "Origin": "@origin"},
            "regex": [r"(?:file|src)\s*[:=]\s*[\"']([^\"']+\.m3u8[^\"']*)"]
        }
    }
}

def encrypt_data(data_dict):
    raw = json.dumps(data_dict, ensure_ascii=False).encode("utf-8")
    iv = get_random_bytes(16)
    cipher = AES.new(KEY, AES.MODE_CBC, iv)
    return base64.b64encode(iv + cipher.encrypt(pad(raw, 16))).decode("utf-8")

def decrypt_data(b64_str):
    raw = base64.b64decode(b64_str)
    cipher = AES.new(KEY, AES.MODE_CBC, raw[:16])
    return json.loads(unpad(cipher.decrypt(raw[16:]), 16).decode("utf-8"))

if os.path.exists(ENC_FILE):
    with open(ENC_FILE, "r", encoding="utf-8") as f:
        config = decrypt_data(f.read().strip())
else:
    config = DEFAULT_CONFIG

# تحديث دومين الكتالوج تلقائياً عند إعادة التوجيه
cat_url = config.get("catalog_base_url", "https://laroza.now")
try:
    r_cat = requests.head(cat_url, headers=HEADERS, allow_redirects=True, timeout=5)
    if r_cat.url:
        p = urlparse(r_cat.url)
        if p.scheme and p.netloc:
            cat_url = f"{p.scheme}://{p.netloc}"
except Exception:
    pass
config["catalog_base_url"] = cat_url
config["live_api_base_url"] = config.get("live_api_base_url", "https://def90.ycnapi.com")

dead = []
for key, data in config.get("extractors", {}).items():
    alive = False
    for d in list(data.get("domains", [])):
        try:
            r = requests.head(f"https://{d}", headers=HEADERS, allow_redirects=True, timeout=5)
            final_host = urlparse(r.url).netloc.lower()
            alive = True
            if final_host and final_host != d:
                config["aliases"][d] = final_host
                if final_host not in data["domains"]:
                    data["domains"].insert(0, final_host)
        except Exception:
            pass
    if not alive:
        dead.append(key)

order = config.get("server_order", [])
config["server_order"] = [s for s in order if s not in dead] + [s for s in order if s in dead]
config["revision"] = config.get("revision", 1) + 1

with open(ENC_FILE, "w", encoding="utf-8") as f:
    f.write(encrypt_data(config))
