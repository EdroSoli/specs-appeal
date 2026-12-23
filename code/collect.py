"""Collects laptops, phones and cars with their prices, and turns the technical words into simple marks from 0 to 10.

Egypt: Compumarts, Kimostore and Dream 2000. Italy: Yeppon. They share their products openly (Shopify feed).
Some more products and all the cars are written by hand in data/by_hand.json, with the source and the day.
The marks are estimates from the parts, not tests. Start it with: python collect.py
"""
import html
import json
import re
import time
import unicodedata
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from datetime import date
from pathlib import Path

HERE = Path(__file__).parent
AGENT = {"User-Agent": "SpecsAppeal/1.0 (student project that compares products)", "Accept-Language": "en"}

# The first line that fits counts, so the strong ones come first.
CHIPS = [(10, r"M[56] (?:Pro|Max)|M6\b|Ultra 9 2\d\dHX|i9-14\d{3}HX|Ryzen 9 9\d{3}HX|Ryzen AI 9"), (9.3, r"\bM5\b|i9-1[34]\d{3}H|Ultra 7 2\d\dHX|i7-1[34]\d{3}HX|Ryzen 9 [78]\d{3}|Ultra 9"), (8.8, r"\bM4\b|Ryzen 7 (?:260|8\d{3}|7\d{3}HX?)|i5-1[34]\d{3}HX|i7-1[34]\d{3}H|Core 9 2\d\dH|Core 7 2\d\dH"), (8, r"Ultra 7|Ryzen AI 7|i7-12\d{3}H|i5-12\d{3}HX|\bM3\b|Ryzen 7 (?:2\d\d|7\d{3}|6\d{3})"),
         (7.3, r"Ultra 5|Core 5 2\d\dH|i5-1[34]\d{3}H|Ryzen AI 5|Snapdragon X|\bM2\b|Ryzen 5 (?:2\d\d|8\d{3}|7\d{3}H)|i5-12\d{3}H"), (6.5, r"A18 Pro|\bM1\b|Core 7 1\d\dU|i7-1[23]\d{2}[UP]|i7-11\d{3}H|i7-1185G7|i7-1165G7|Ryzen 7"), (5.7, r"Core 5 1\d\dU|\bCore 5\b|i5-1[23]\d{2}[UP]|i7-1[01]\d{3}H|i5-11\d\dG7|i5-1[01]\d{3}H|Ryzen 5"), (4.6, r"i7-10\d{3}U|i7-(?:8|9)\d{3}H|i5-9\d{3}H|i5-8\d{3}H"),
         (4, r"Core 3 1\d\dU|i3-1[23]\d{2}U|i5-10\d{3}U|i7-8\d{3}U|i7-10\d{2}G|Ryzen 3"), (3.3, r"i5-8\d{3}U|i3-1[01]\d{2,3}|Core 3|Core i3|Kompanio"), (2.4, r"i[57]-[67]\d{3}"), (1.4, r"i[357]-[2345]\d{3}|Celeron|Pentium|\bN\d{3,4}\b|\bA\d{1,2}-|Athlon")]
GRAPHICS = [(10, r"RTX ?5090|RTX ?4090"), (9.5, r"RTX ?5080|RTX ?4080"), (9.1, r"RTX ?5070 ?Ti"), (8.6, r"RTX ?5070|RTX ?4070"), (8, r"RTX ?5060|RTX ?3080"), (7.4, r"RTX ?4060|RTX ?3070"), (7, r"RTX ?5050"), (6.6, r"RTX ?4050|RTX ?3060"), (5.4, r"RTX ?3050|RX ?6[56]\d\d|RTX ?A2000|RTX ?2060"), (4.4, r"RTX ?2050|GTX ?16\d\d|T1000|T1200|T600|P[23]\d00\b"), (4, r"M[3456] (?:Pro|Max)|\bM[56]\b"), (3.3, r"\bM[234]\b|Arc|8[46-9]0M|78\dM|MX\d{3}|P1000|P[56][02]0|T500"), (2.4, r"Iris|Radeon|Adreno|\bM1\b|A18")]
PHONE_CHIPS = [(10, r"8 Elite Gen 5|A19 Pro|A20|Dimensity 9500|Tensor G6 Max"), (9.3, r"8 Elite|\bA19\b|Dimensity 9400|Exynos 2600|A18 Pro"), (8.6, r"8 Gen 3|\bA18\b|Tensor G[56]|Exynos 2[45]00|Dimensity 8[45]\d0|8s Gen 4|\bA17\b"), (7.7, r"8s Gen 3|8 Gen 2|\bA16\b|Dimensity 83\d0|7\+ Gen"), (7, r"\bA15\b|7 Gen [345]"), (6.4, r"\bA14\b"), (5.8, r"\bA13\b"), (6.6, r"7s? Gen [345]|Exynos 1[56]80|Tensor G[34]|Dimensity 7[34]\d0|Kirin 9|Kirin 8"), (5.5, r"6s? Gen [345]|Exynos 1[34]80|Exynos 1610|Dimensity 70\d\d|Dimensity 7[012]"), (4.3, r"Exynos 1330|Dimensity 6\d{3}|4s? Gen|Helio G[19]\d\d?|Snapdragon 6[89]\d"), (3, r"Helio|Snapdragon|Unisoc|Tiger|T\d{3,4}")]


def grade(text, table, other=0.0):
    return next((points for points, words in table if re.search(words, text, re.I)), other)


def read(url, wait=45):
    for attempt in range(3):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=AGENT), timeout=wait) as answer:
                return answer.read(15_000_000).decode("utf-8", "replace")
        except OSError as problem:
            if attempt == 2:
                raise
            time.sleep((20 if getattr(problem, "code", 0) == 429 else 3) * (attempt + 1))


def plain(code):
    text = unicodedata.normalize("NFKC", html.unescape(re.sub(r"<[^>]+>", " ", code or "")))
    return re.sub(r"\s+", " ", text.replace("™", "").replace("®", "")).strip()


def level(value, steps):
    """steps: (value, points), from small to big. Between two steps it goes up slowly."""
    if value <= steps[0][0]:
        return steps[0][1]
    for (a, x), (b, y) in zip(steps, steps[1:]):
        if value <= b:
            return round(x + (y - x) * (value - a) / (b - a), 1)
    return steps[-1][1]


def laptop_marks(chip, graphics, ram, disk, inch, screen="", weight=0, power=0):
    speed, game = grade(chip, CHIPS, 3), max(grade(graphics, GRAPHICS, 1), grade(chip, GRAPHICS, 1) if re.search(r"\bM\d|A18", chip) else 1)
    gaming, apple = game >= 5, bool(re.search(r"\bM\d\b|A18", chip))
    carry = level(weight, [(1, 10), (1.3, 9), (1.6, 7), (2, 5), (2.5, 2.5), (3.2, 1)]) if weight else level(inch, [(12, 9.5), (13.5, 9), (14.2, 8), (15.6, 5.5), (16.2, 4.7), (17.5, 2)]) - (2 if gaming else 0)
    last = level(power, [(35, 3), (42, 4.5), (55, 6.5), (70, 8), (90, 9)]) + (1.8 if apple else 0) - (3 if gaming else 0) if power else 9 if apple else 2.8 if gaming or re.search(r"\d(?:H|HX)\b", chip) else 7.8 if re.search(r"Ultra \d \d{3}[UV]|Snapdragon X|Ryzen AI", chip) else 4 if re.search(r"i[357]-(?:[2-9]\d{3}|10\d{3})", chip) else 5.8
    picture = 5 + (1.8 if re.search(r"QHD|2[.,]?[58]K|3K|4K|2560|2880|Retina|WQXGA", screen, re.I) else 0) + (1.7 if re.search("OLED", screen, re.I) else 0) + (0.8 if re.search(r"1[246]5 ?Hz|144|240|120 ?Hz", screen) else 0) + (1.5 if apple else 0) - (2 if re.search(r"\bHD\b", screen) and not re.search("FHD|Full", screen) else 0)
    top = lambda v: max(0, min(10, round(v, 1)))
    return {"speed": top(speed * 0.75 + level(ram, [(4, 1), (8, 5), (16, 8.5), (32, 10)]) * 0.25), "game": top(game), "carry": top(carry), "battery": top(last), "screen": top(picture), "space": level(disk, [(64, 0.5), (128, 2), (256, 4), (512, 7), (1024, 9), (2048, 10)]), "memory": level(ram, [(4, 1), (8, 4.5), (16, 8), (24, 9), (32, 10)])}


def number(text, words, other=0):
    m = re.search(words, text, re.I)
    return float(m[1].replace(",", ".")) if m else other


def laptop(title, price, url, shop, used, day):
    """Read the parts from the name of the product. When a part is missing, we do not guess and leave it out."""
    t = plain(title)
    chip = re.search(r"(?:Core )?(?:Ultra [579] \d{3}\w*|i[3579][- ]?\d{3,5}\w*|Core [3579] \d{3}\w*|(?:AMD )?Ryzen (?:AI )?[3579](?: Pro)?[ -]+(?:PRO )?\d{3,4}\w*|Snapdragon X[\w -]{0,9}|Celeron \w+|Apple M\d(?: Pro| Max)?|\bM[1-6](?: Pro| Max)?\b)", t, re.I)
    ram = re.search(r"(\d{1,3}) ?GB (?:of )?(?:DDR\d|LPDDR\d|RAM|Ram|unified|memory)|RAM ?(\d{1,3}) ?GB|(\d{1,3}) ?GB[^|,/–-]{0,14}RAM", t, re.I)
    disk = re.search(r"(\d(?:\.\d)?) ?TB|(?:SSD|NVMe|M\.2|Storage)[^|,\d]{0,12}(\d{3,4}) ?GB|(\d{3,4}) ?GB[^|,]{0,26}(?:SSD|NVMe|M\.2)", t, re.I)
    inch = number(t, r"(1[1-8](?:[.,]\d{1,2})?)[ -]*(?:″|′′|′|”|\"|''|’’|inch|-inch|in\b)", 0)
    if not (chip and ram and disk and inch) or not 5000 < price < 700000:
        return None
    ram_size, disk_size = int(next(g for g in ram.groups() if g)), int(float(disk[1]) * 1024) if disk[1] else int(disk[2] or disk[3])
    graphics = re.search(r"RTX ?A?\d{4}(?: ?Ti)?|GTX ?\d{4}|RX ?\d{4}\w?|Quadro \w+|Iris Xe|Arc \w+|Radeon \w+|MX\d{3}", t, re.I)
    if ram_size > 128 or disk_size not in range(100, 9000):
        return None
    screen = " ".join(re.findall(r"OLED|W?QXGA\+?|W?QHD\+?|2[.,][58]K|3K|4K|FHD\+?|WUXGA|\bHD\b|\d{3} ?Hz", t))
    name = re.split(r"\s[|–—(/]\s?|\(|,| - |\bIntel\b|\bAMD\b|\bCore\b|\bRyzen\b|\bApple M\d|\bi[3579]-|\bRTX\b|\bLaptop\b|\bNotebook\b|\d+ ?GB", t)[0].strip(" -–")
    name = re.sub(r"^(?:Pre-Owned|Used|Refurbished)\s+", "", name, flags=re.I)
    if len(name) < 5:
        return None
    parts = {"chip": re.sub(r"\s+", " ", chip[0]).replace("AMD ", ""), "graphics": graphics[0] if graphics and "Graphics" not in graphics[0] else "", "ram": ram_size, "disk": disk_size, "inch": inch, "screen": screen}
    return {"kind": "laptop", "land": "EG", "name": name[:70], "price": round(price), "used": used, "url": url, "shop": shop, "day": day, "parts": parts, "marks": laptop_marks(parts["chip"], parts["graphics"], ram_size, disk_size, inch, screen), "os": "macOS" if "macbook" in t.lower() else "Chrome OS" if "chromebook" in t.lower() else "Windows"}


def phone_marks(chip, ram, disk, battery, camera, years, inch, plus=0):
    speed = grade(chip, PHONE_CHIPS, 3)
    apple = bool(re.search(r"\bA1[6-9]|\bA20", chip))
    return {"speed": round(min(10, speed * 0.85 + level(ram, [(3, 0.2), (4, 0.4), (8, 1.1), (12, 1.5)])), 1), "camera": round(min(10, camera), 1), "battery": round(min(10, level(battery, [(3500, 4), (4500, 5.5), (5200, 7), (6500, 8.7), (7500, 10)]) + (2 if apple and battery < 4500 else 0.5 if apple else 0)), 1), "life": level(years, [(1, 1.5), (2, 3), (4, 6), (6, 8.7), (7, 10)]) if years else 3.5, "space": level(disk, [(64, 1.5), (128, 5), (256, 8), (512, 10)]), "small": level(inch, [(6.1, 10), (6.35, 9), (6.6, 6), (6.8, 3.5), (7, 2)])}


def camera_mark(text, speed):
    """An estimate: a good chip helps, stabilisation helps, a real zoom lens helps. Many megapixels alone do not."""
    zoom, ois = bool(re.search(r"telephoto|periscope", text, re.I)), "OIS" in text
    return 1.8 + speed * 0.52 + (1.1 if ois else 0) + (1.7 if zoom else 0) + (0.4 if re.search(r"ultra-?wide", text, re.I) else 0)


def phone(item, shop, day):
    title, body, price = plain(item["title"]), plain(item.get("body_html")), float(item["variants"][0]["price"])
    size = re.search(r"\((\d+) ?(GB|TB) ?/ ?(\d+) ?GB Ram ?/ ?(\d(?:\.\d+)?) Inch", title, re.I)
    if not size or price < 4000:
        return None
    chip = (re.search(r"Chipset:\s*(.{3,70}?)\s+(?:CPU|GPU):", body) or [0, ""])[1]
    battery = int(number(body, r"Battery\s+Type:?\s*[^\d]{0,30}(\d{4,5})\s*mAh", 0) or number(body, r"(\d{4,5}) ?mAh", 0))
    if not chip or not battery:
        return None
    disk, ram, inch = int(size[1]) * (1024 if size[2].upper() == "TB" else 1), int(size[3]), float(size[4])
    years = int(number(body, r"Up To (\d) Major", 0)) or (5 if "iPhone" in title else 0)
    main = body.split("Main Camera", 1)[-1].split("Selfie", 1)[0]
    name = re.sub(r"\s*(?:Dual S[Ii][Mm].*|Original Used.*|\(.*)$", "", title).strip()
    return {"kind": "phone", "land": "EG", "name": name, "price": round(price), "used": "Used" in title, "url": f"https://{shop}/products/{item['handle']}", "shop": shop, "day": day, "os": "iOS" if "iPhone" in name else "Android",
            "parts": {"chip": chip, "ram": ram, "disk": disk, "inch": inch, "battery": battery, "net": "5G" if "5G" in title else "4G", "years": years}, "marks": phone_marks(chip, ram, disk, battery, camera_mark(main, grade(chip, PHONE_CHIPS, 3)), years, inch)}


def feed(shop, fetch=read, pause=0.8, part=""):
    """All products of one shop, or of one part of it. The shops allow this feed in their rules for programs."""
    found = []
    for page in range(1, 14):
        items = json.loads(fetch(f"https://{shop}{'/collections/' + part if part else ''}/products.json?limit=250&page={page}"))["products"]
        found += items
        if len(items) < 250:
            break
        time.sleep(pause)
    return found


def from_shop(shop, items, day):
    found = []
    for x in items:
        v = x["variants"][0]
        if not v.get("available"):
            continue
        if x["product_type"].upper() == "MOBILE PHONE":
            found.append(phone(x, shop, day))
        elif re.fullmatch(r"(?:used )?laptops?", x["product_type"], re.I):
            used = bool(re.search(r"used|pre-owned|refurb", x["product_type"] + " " + x["title"], re.I))
            found.append(laptop(x["title"], float(v["price"]), f"https://{shop}/products/{x['handle']}", shop, used, day))
    return [x for x in found if x]


# --- Yeppon, a big shop in Italy. The names are long, so the parts come from the name and the text together. ------------

CHIP = r"(?:Core )?Ultra [579] \d{3}\w*|i[3579][- ]?\d{3,5}\w*|Core [3579] \d{3}\w*|Ryzen (?:AI )?(?:Max\+? )?[3579](?: Pro)?[ -]+(?:PRO )?\d{3,4}\w*|Snapdragon X[\w -]{0,9}|Celeron \w+|Processor N\d+|(?-i:\bN\d{3}\b|(?<![./²])\bM[1-6](?: Pro| Max)?\b(?!\.2)|A18 Pro)"
SERIES = r"EliteBook[\w ]{0,12}|ProBook[\w ]{0,10}|ZBook[\w ]{0,14}|OmniBook[\w ]{0,10}|Pavilion[\w ]{0,8}|Victus[\w ]{0,8}|OMEN[\w ]{0,8}|ThinkPad [\w -]{2,16}|ThinkBook [\w -]{2,14}|IdeaPad [\w -]{2,16}|Yoga [\w -]{2,14}|Legion [\w -]{2,12}|\bLOQ[\w ]{0,8}|Vivobook[\w -]{0,12}|Zenbook[\w -]{0,12}|ExpertBook[\w -]{0,10}|ROG [\w -]{3,16}|TUF Gaming[\w -]{0,8}|ProArt[\w -]{0,8}|Aspire[\w -]{0,12}|Nitro[\w -]{0,10}|Swift[\w -]{0,10}|TravelMate[\w -]{0,12}|Extensa[\w -]{0,8}|Predator[\w -]{0,12}|Latitude[\w -]{0,10}|Inspiron[\w -]{0,8}|Vostro[\w -]{0,8}|Precision[\w -]{0,8}|\bXPS[\w -]{0,6}|Dell Pro[\w -]{0,10}|Alienware[\w -]{0,8}|Surface [\w -]{3,18}|Galaxy (?:Chrome)?[Bb]ook[\w ]{0,8}|MacBook (?:Air|Pro|Neo)|Chromebook[\w ]{0,8}|Katana[\w ]{0,6}|Cyborg[\w ]{0,6}|Stealth[\w ]{0,6}|Raider[\w ]{0,6}|Vector[\w ]{0,6}|(?-i:Modern \d\d)[\w ]{0,6}|Prestige[\w ]{0,8}|Toughbook[\w ]{0,6}|Portégé[\w -]{0,8}|Tecra[\w -]{0,8}|MateBook[\w ]{0,8}"
BRANDS = {"HP": "HP", "HEWLETT PACKARD": "HP", "LENOVO": "Lenovo", "ASUS": "ASUS", "ACER": "Acer", "DELL": "Dell", "APPLE": "Apple", "MSI": "MSI", "SAMSUNG": "Samsung", "MICROSOFT": "Microsoft", "DYNABOOK": "Dynabook", "PANASONIC": "Panasonic", "GIGABYTE": "Gigabyte", "LG": "LG", "HUAWEI": "Huawei", "HONOR": "Honor", "RAZER": "Razer"}


def first(words, *texts):
    """The first match in the name, then in the text."""
    return next((m for t in texts if (m := re.search(words, t, re.I))), None)


def tidy(name):
    name = re.sub(r"\s+(?:Notebook|Computer|Portatile|Laptop|PC|con|per|Business|Copilot|Processore|Intel|AMD|Core|Display|da|di|e|in|un|Windows|FHD|Full|colore|RAM|SSD|DDR\d|Wi|Touch\w*|WUXGA|Convertibile)\b.*$", "", " ".join(name.split()), flags=re.I)
    name = re.sub(r"\s+(?:[A-Z]{1,4}\d+[A-Z][A-Z\d]{2,}|\d+ ?GB.*|[A-Z\d]{8,})\b.*$", "", name)
    return re.sub(r"\s+(?:No\w*|Co\w*|Po\w*|Wo\w*|i\d(?:-\d*)?|[A-Za-z])$", "", name).replace(" Essent", " Essential").replace("Essentialial", "Essential").strip(" -–")


def yeppon_laptop(x, day):
    title, body, price = plain(x["title"]).replace("''", '"'), plain(x.get("body_html"))[:9000].replace("''", '"'), float(x["variants"][0]["price"])
    brand = BRANDS.get(x.get("vendor", "").upper()) or next((v for k, v in BRANDS.items() if re.search(rf"\b{k}\b", title, re.I)), "")
    chip, series = first(CHIP, title, body[:4000]), first(SERIES, title, body[:1500])
    ram = first(r"(\d{1,3}) ?GB (?:di )?(?:RAM|DDR\d|LPDDR|memoria (?:RAM|unificata|interna))|RAM (?:da |di )?(\d{1,3}) ?GB", title, body[:5000])
    disk = first(r"(\d) ?TB|(\d{3,4}) ?GB (?:di )?(?:SSD|NVMe|M\.2|eMMC|UFS|PCIe|storage|archiviazione)|SSD (?:NVMe )?(?:da |di )?(\d{3,4}) ?GB|\b(256|512|1024) ?GB\b", title, body[:5000])
    size = first(r"\b(1[1-8](?:[.,]\d{1,2})?) ?(?:\"|”|″|pollici|inch|')", title, body[:3000])
    if chip and re.match(r"M\d", chip[0]) and brand != "Apple":
        chip = None
    if not (brand and chip and ram and disk and size and series) or not 120 < price < 7000:
        return None
    ram, disk, inch = int(next(g for g in ram.groups() if g)), int(disk[1]) * 1024 if disk[1] else int(next(g for g in disk.groups()[1:] if g)), float(size[1].replace(",", "."))
    if ram > 128 or ram < 4 or disk > 9000:
        return None
    graphics = first(r"RTX ?(?:PRO )?A?\d{4}(?: ?Ti)?|GTX ?\d{4}|Arc \w+|Radeon \w+|MX\d{3}", title, body[:4000])
    screen = " ".join(dict.fromkeys(re.findall(r"OLED|W?QXGA\+?|W?QHD\+?|2[.,][58]K|3K|4K|FHD\+?|WUXGA|Retina|1[246][045] ?Hz", title + " " + body[:4000])))[:40]
    weight, power = number(body, r"(?:peso|pesa)[^.]{0,60}?(\d[.,]\d{1,2}) ?kg", 0), number(body, r"(\d{2,3}(?:[.,]\d)?) ?Wh\b", 0)
    name = brand + " " + re.sub(rf"^{brand}\s+", "", tidy(series[0]), flags=re.I)
    used = bool(re.search(r"ricondizionat|refurb|\bgrade [abc]\b|usato", title + " " + " ".join(x["tags"]) + body[:1500], re.I))
    parts = {"chip": re.sub(r"\s+", " ", chip[0]), "graphics": graphics[0] if graphics and "Graphics" not in graphics[0] else "", "ram": ram, "disk": disk, "inch": inch, "screen": screen, **({"weight": weight} if 0.8 < weight < 4 else {})}
    return {"kind": "laptop", "land": "IT", "name": name[:60], "price": round(price), "used": used, "url": f"https://www.yeppon.it/products/{x['handle']}", "shop": "yeppon.it", "day": day, "parts": parts,
            "marks": laptop_marks(parts["chip"], parts["graphics"], ram, disk, inch, screen, parts.get("weight", 0), power if 30 <= power <= 100 else 0), "os": "macOS" if "MacBook" in name else "Chrome OS" if re.search("chromebook|chrome ?os", title, re.I) else "Windows"}


# Facts about iPhones: the chip and the year. Apple gives new software for about seven years.
IPHONES = {"11": ("A13", 2019), "12": ("A14", 2020), "13": ("A15", 2021), "14": ("A15", 2022), "14 Pro": ("A16", 2022), "15": ("A16", 2023), "15 Pro": ("A17 Pro", 2023), "16": ("A18", 2024), "16 Pro": ("A18 Pro", 2024), "17": ("A19", 2025), "17 Pro": ("A19 Pro", 2025), "Air": ("A19 Pro", 2025), "SE 2020": ("A13", 2020), "SE 2022": ("A15", 2022), "16e": ("A18", 2025), "17e": ("A19", 2026)}
def iphone_size(model):
    """The screen, in inches."""
    n = int((re.match(r"\d+", model) or [0])[0])
    if "SE" in model:
        return 4.7
    if "mini" in model:
        return 5.4
    if n == 11:
        return 6.5 if "Max" in model else 5.8 if "Pro" in model else 6.1
    if "Max" in model:
        return 6.9 if n >= 16 else 6.7
    return 6.5 if "Air" in model else 6.7 if "Plus" in model else 6.3 if n >= 17 and "e" not in model or n == 16 and "Pro" in model else 6.1


# The promise of the maker: how many years of new software, and from which year.
PROMISE = [(r"Galaxy S24|Z (?:Flip|Fold) ?6", 7, 2024), (r"Galaxy S25|Z (?:Flip|Fold) ?7", 7, 2025), (r"Galaxy S26|Z (?:Flip|Fold) ?8", 7, 2026), (r"Galaxy A16", 6, 2024), (r"Galaxy A(?:17|26|36|56)", 6, 2025), (r"Galaxy A(?:18|27|37|57)", 6, 2026), (r"Pixel 8", 7, 2023), (r"Pixel 9", 7, 2024), (r"Pixel 10", 7, 2025)]


def promise(name, day):
    return next((max(1, years + start - int(day[:4])) for words, years, start in PROMISE if re.search(words, name)), 0)


def network(chip, title):
    if m := re.search(r"\b([45])G\b", title):
        return m[0]
    return "5G" if re.search(r"Dimensity|Tensor|Elite|Snapdragon.*Gen|Exynos ?(?:1[2-6]80|1610|2\d00)|A1[4-9]|A20", chip) else "4G"


def milliamps(text):
    return next((v for v in (int(m.replace(".", "")) for m in re.findall(r"\b(\d\.?\d{3}) ?mAh", text)) if 2500 <= v <= 9999), 0)


PHONE_CHIP = r"Snapdragon ?(?:8|7s?|6s?|4s?|\d{3})\+?(?: ?(?:Elite|s))?(?: ?Gen ?\d)?|Dimensity ?\d{3,4}\w?|Helio ?[GP]\d{2,3}|Exynos ?\d{3,4}|Tensor ?G\d|Unisoc ?\w?\d{3,4}|\bT\d{3,4}\b"
APPLE_CHIP = r"\bA(?:1[3-9]|20)(?: Pro)?\b"


def yeppon_phone(x, day):
    title, body, price = plain(x["title"]).replace("''", '"'), plain(x.get("body_html"))[:9000].replace("''", '"'), float(x["variants"][0]["price"])
    if not 60 < price < 3000 or re.search(r"\bcover\b|custodia|pellicola|\bcavo\b|caricab|tablet|watch|vetro temp|anziani", title, re.I):
        return None
    size = first(r"\b([5-8][.,]\d{1,2}) ?(?:\"|”|″|pollici|')", title, body[:4000])
    disk = first(r"\b(1|2) ?TB|\b\d{1,2} ?(?:GB)?[/+-] ?(64|128|256|512) ?GB|\b(64|128|256|512) ?GB", title, body[:4000])
    apple = re.search(r"iPhone (SE \d{4}|SE|Air|1\de?(?: ?mini)?(?: Plus)?(?: Pro)?(?: Max)?|1\d)", title, re.I)
    used = bool(re.search(r"\[?grade [abc]|ricondizionat|usato|refurb", title + " " + " ".join(x["tags"]) + body[:1500], re.I))
    if apple:
        model = re.sub(r"(?i)pro", "Pro", re.sub(r"(?i)max", "Max", re.sub(r"(?i)plus", "Plus", apple[1])))
        base = "Air" if "Air" in model else re.sub(r" (?:Max|Plus|mini)", "", model)
        told = first(APPLE_CHIP, body)
        chip, year = IPHONES.get(base) or IPHONES.get(base.replace(" Pro", "")) or (told[0] if told else "", 2026 if base.startswith("18") else 0)
        name, ram, years, brand = f"Apple iPhone {model}", 0, max(1, year + 7 - int(day[:4])) if year else 0, "iOS"
        plus = 1 if base.endswith("Pro") else 0
        size = size if base.startswith("18") or base not in IPHONES else re.match(r"(.*)", str(iphone_size(model)))
    else:
        brand = next((b for b in ("Samsung", "Xiaomi", "Motorola", "Oppo", "Honor", "Google", "Realme", "TCL", "Nokia", "Vivo", "OnePlus", "Nothing", "ZTE", "Huawei", "Fairphone", "Infinix", "Tecno", "CMF") if re.search(rf"\b{b}\b", title + " " + x.get("vendor", ""), re.I)), "")
        model = first(r"Galaxy (?:Z (?:Flip|Fold) ?\d(?: (?:FE|Ultra))?|(?:S|A|M|XCover) ?\d{1,2}(?: ?(?:Ultra|Plus|FE|Edge)|\+|s|e)?)(?: 5G)?|(?:Redmi|POCO)(?: Note)? ?[A-Z]?\d{1,2}[A-Z]?(?: Pro\+?| Ultra| Plus)?(?: 5G)?|Xiaomi \d{2}[TA]?(?: Pro| Ultra| Lite)?|(?:Moto |Motorola )(?:Moto )?(?:G|E|Edge|Razr) ?\d{2,3}(?: ?(?:Power|Neo|Fusion|Pro|Ultra|Plus))?(?: 5G)?|Reno ?\d{1,2} ?(?:F|FS|Pro)?(?: 5G)?|Find X\d(?: Pro| Lite)?|OPPO A\d{1,2}\w?(?: 5G)?|Pixel \d{1,2}a?(?: Pro(?: XL)?)?|Honor (?:Magic ?\d\w*(?: Pro| Lite)?|\d{2,3}(?: Lite| Pro| Smart)?|X\d\w)|Realme (?:C|GT ?|Note )?\d{1,3}\w?(?: Pro\+?)?|(?:CMF |Nothing )Phone \(?\d\w?\)?(?: Pro)?|(?:Blade|Nubia) \w{2,7}(?: \d)?(?: (?:Design|GT|Pro))?|TCL [K\d]\w*(?: 5G)?", title, body[:900])
        told = first(PHONE_CHIP, title, body)
        memory = first(r"\b(\d{1,2}) ?GB (?:di )?RAM|RAM (?:da |di )?(\d{1,2}) ?GB|\b(\d{1,2}) ?(?:GB)? ?[/+-] ?(?:64|128|256|512) ?GB|RAM: (\d{1,2}) ?GB", title, body)
        if not (brand and model and told and memory):
            return None
        name, chip, ram, plus = model[0], told[0], int(next(g for g in memory.groups() if g)), 0
        name = re.sub(r"\s+", " ", name if name.lower().startswith(brand.lower()) else f"{brand} {name}")
        name, years = re.sub(r"\bmoto (?=[ge]\d)", "Moto ", name).replace("Moto g", "Moto G").replace("Moto e", "Moto E"), promise(name, day)
        brand = "Android"
    if not (size and disk and chip):
        return None
    disk, inch, battery = int(disk[1]) * 1024 if disk[1] else int(next(g for g in disk.groups()[1:] if g)), float(size[1].replace(",", ".")), milliamps(title + " " + body)
    camera = camera_mark(("OIS " if re.search(r"\bOIS\b|stabilizzazione ottica", body) or apple else "") + ("telephoto " if plus or re.search(r"teleobiettivo|periscop|zoom ottico [35]", body, re.I) else "") + ("ultrawide" if re.search(r"ultra.?(?:wide|grandangol)", body, re.I) or apple else ""), grade(chip, PHONE_CHIPS, 3))
    if apple and not battery:
        battery = 3300 if inch < 6.2 else 3700 if inch < 6.5 else 4500
    return {"kind": "phone", "land": "IT", "name": name, "price": round(price), "used": used, "url": f"https://www.yeppon.it/products/{x['handle']}", "shop": "yeppon.it", "day": day, "os": brand,
            "parts": {"chip": chip, "ram": ram, "disk": disk, "inch": inch, "battery": milliamps(title + " " + body), "net": network(chip, title), "years": years}, "marks": phone_marks(chip, ram or 8, disk, battery or 4500, camera, years, inch)}


# --- Dream 2000, a shop in Egypt. The text is in Arabic. ----------------------------------------------------------------

ARABIC = [(r"[\u200e\u200f\u2066-\u2069\u202a-\u202e]", ""), (r"بوصة|بوصه|إنش|انش", " inch"), (r"جيجابايت|جيجا بايت|جيجا", " GB"), (r"تيرابايت|تيرا", " TB"), (r"مللي ?أمبير|مللي ?امبير|مللي أمبي|ملي امبير", " mAh"), (r"رام", " RAM"), ("،", ","),
          ("سامسونج|سامسونغ", "Samsung"), ("جالاكسي|جلاكسي|جالكسي", "Galaxy"), ("شاومي", "Xiaomi"), ("ريدمي", "Redmi"), ("بوكو", "POCO"), ("نوت", "Note"), ("أوبو|اوبو", "Oppo"), ("رينو", "Reno"), ("فيفو", "Vivo"), ("هونر", "Honor"), ("ماجيك", "Magic"), ("إنفينيكس|انفينكس|انفينيكس", "Infinix"), ("هوت", "Hot"), ("سمارت", "Smart"), ("تكنو", "Tecno"), ("سبارك", "Spark"), ("كامون", "Camon"), ("نوكيا", "Nokia"), ("ايتل|آيتل|إيتل", "Itel"), ("آبل|ابل|أبل", "Apple"), ("آيفون|ايفون|أيفون", "iPhone"), ("برو", "Pro"), ("ماكس", "Max"), ("بلس", "Plus"), ("ألترا|الترا", "Ultra"), ("لايت", "Lite"), ("إير|اير", "Air"),
          ("لينوفو", "Lenovo"), ("آيديا باد|ايديا باد|أيديا باد", "IdeaPad"), ("سليم", "Slim"), ("أسوس|اسوس", "ASUS"), ("فيفوبوك|فيفو بوك", "Vivobook"), ("ديل", "Dell"), ("ايسر|أيسر|إيسر", "Acer"), ("إنتل|انتل", "Intel"), ("كور", "Core"), ("ألعاب|جيمنج", "Gaming"), ("ماك بوك|ماكبوك", "MacBook"), ("رايزن", "Ryzen")]


def latin(text):
    for words, new in ARABIC:
        text = re.sub(words, new, text)
    return re.sub(r"\s+", " ", text)


def dream(x, day):
    title, body, price = latin(plain(x["title"])), latin(plain(x.get("body_html"))), float(x["variants"][0]["price"])
    url, tags = f"https://dream2000.com/products/{x['handle']}", " ".join(x["tags"])
    if "collection:laptop" in tags:
        full = title + " , " + body
        chip, ram, disk = first(CHIP, full), first(r"(\d{1,3}) ?GB(?: RAM| DDR| LPDDR)?\b(?! ?(?:SSD|GDDR|NVMe|M\.2))|الذاكرة: ?(\d{1,3})", full), first(r"(\d) ?TB|(\d{3,4}) ?GB[^,|]{0,20}SSD|SSD[^,|\d]{0,8}(\d{3,4})", full)
        size, series = first(r"\b(1[1-8](?:[.,]\d)?) ?(?:\"|”|″|inch|')", full), first(SERIES + r"|Slim \d\w?|\bV1[45]\b|\b1[4567]s?-\w{6,}", title)
        if not (chip and ram and disk and size and series) or not 9000 < price < 700000:
            return None
        ram, disk = int(next(g for g in ram.groups() if g)), int(disk[1]) * 1024 if disk[1] else int(disk[2] or disk[3])
        if ram not in (4, 8, 12, 16, 18, 24, 32, 36, 48, 64):
            return None
        graphics = first(r"RTX ?(?:PRO )?A?\d{4}(?: ?Ti)?|GTX ?\d{4}|Arc \w+|Radeon \w+|MX\d{3}", full)
        brand = BRANDS.get(x.get("vendor", "").upper(), x.get("vendor", ""))
        screen = " ".join(dict.fromkeys(re.findall(r"OLED|W?QXGA\+?|W?QHD\+?|2[.,]?[58]?K|FHD\+?|WUXGA|1[246][045] ?Hz", full)))[:40]
        name = brand + " " + re.sub(rf"^{brand}\s+", "", tidy(re.sub(r"[\u0600-\u06ff].*", "", series[0])), flags=re.I)
        parts = {"chip": chip[0], "graphics": graphics[0] if graphics and "Graphics" not in graphics[0] else "", "ram": ram, "disk": disk, "inch": float(size[1].replace(",", ".")), "screen": screen}
        return {"kind": "laptop", "land": "EG", "name": name[:60], "price": round(price), "used": False, "url": url, "shop": "dream2000.com", "day": day, "parts": parts, "marks": laptop_marks(parts["chip"], parts["graphics"], ram, disk, parts["inch"], screen), "os": "macOS" if "MacBook" in name else "Windows"}
    name = re.sub(r"\s*(?:\d+ ?(?:GB|TB).*|[\u0600-\u06ff(,|-].*)$", "", title).strip()
    chip, size, battery = first(APPLE_CHIP if "iPhone" in title else PHONE_CHIP, body), first(r"\b([5-8]\.\d{1,2}) ?inch", body), milliamps(body)
    ram, disk = first(r"(\d{1,2}) ?GB(?: \(?RAM|[^\d]{0,12}RAM)|RAM\)?:? ?(\d{1,2})|الذاكرة: ?(\d{1,2}) ?GB", body + " " + title), first(r"(?:التخزين|تخزين|الذاكرة الداخلية)[^\d]{0,12}(\d{2,4}) ?GB|\b(64|128|256|512) ?GB", body + " " + title)
    if not (chip and size and battery and ram and disk and len(name) > 5) or not 3500 < price < 200000:
        return None
    ram, disk, inch, chip = int(next(g for g in ram.groups() if g)), int(disk[1] or disk[2]), float(size[1]), chip[0]
    known = re.search(r"iPhone (Air|1\de?)", name)
    years = max(1, (IPHONES.get(known[1]) or ("", 2026))[1] + 7 - int(day[:4])) if known else promise(name, day)
    if not 1 < ram < 25:
        return None
    camera = camera_mark(("OIS " if re.search(r"\bOIS\b|تثبيت بصري|مثبت بصري", body) or "iPhone" in name else "") + ("telephoto" if re.search(r"تليفوتو|تقريب بصري|telephoto|بريسكوب", body, re.I) or "iPhone" in name and "Pro" in name else ""), grade(chip, PHONE_CHIPS, 3))
    return {"kind": "phone", "land": "EG", "name": name[:60], "price": round(price), "used": False, "url": url, "shop": "dream2000.com", "day": day, "os": "iOS" if "iPhone" in name else "Android",
            "parts": {"chip": chip, "ram": ram, "disk": disk, "inch": inch, "battery": battery, "net": network(chip, title), "years": years}, "marks": phone_marks(chip, ram, disk, battery, camera, years, inch)}


def in_stock(items):
    return [x for x in items if any(v.get("available") for v in x["variants"])]


def yeppon(day, fetch=read):
    laptops = [yeppon_laptop(x, day) for part in ("notebook", "apple-macbook", "notebook-ricondizionati") for x in in_stock(feed("yeppon.it", fetch, part=part)) if x["product_type"] == "Notebook"]
    phones = [yeppon_phone(x, day) for part in ("smartphone-android", "smartphone-samsung", "samsung-galaxy", "iphone", "iphone-ricondizionati", "mini-smartphone", "oppo-smartphone") for x in in_stock(feed("yeppon.it", fetch, part=part))]
    return [x for x in laptops + phones if x]


def dream2000(day, fetch=read):
    return [y for part in ("laptop", "mobiles") for x in in_stock(feed("dream2000.com", fetch, part=part)) if (y := dream(x, day))]


def one_of_each(items):
    """The same laptop comes in five colours. Keep the cheapest one."""
    best = {}
    for x in items:
        p = x["parts"]
        key = (x["land"], x["kind"], x["used"], x["name"].lower().replace(" 5g", "")[:18] if x["kind"] == "laptop" else x["name"].lower().replace(" 5g", ""), p.get("chip", "").lower(), p.get("graphics", "").lower(), p.get("ram"), p.get("disk"), p.get("inch") if x["kind"] == "laptop" else 0)
        if key not in best or x["price"] < best[key]["price"]:
            best[key] = x
    return list(best.values())


def by_hand(file=HERE / "data" / "by_hand.json"):
    d, found = json.loads(file.read_text(encoding="utf-8")), []
    for r in d["laptops"]:
        name, price, source, os, chip, graphics, ram, disk, inch, screen, weight, power, used = r
        found.append({"kind": "laptop", "land": "IT", "name": name, "price": price, "used": used, "os": os, "parts": {"chip": chip, "graphics": graphics, "ram": ram, "disk": disk, "inch": inch, "screen": screen, "weight": weight}, "marks": laptop_marks(chip, graphics, ram, disk, inch, screen, weight, power), **d["sources"][source]})
    for r in d["phones"]:
        name, price, source, chip, ram, disk, inch, battery, camera, years = r
        found.append({"kind": "phone", "land": "IT", "name": name, "price": price, "used": False, "os": "iOS" if "iPhone" in name else "Android", "parts": {"chip": chip, "ram": ram, "disk": disk, "inch": inch, "battery": battery, "net": "4G" if "4G" in name else "5G", "years": years}, "marks": phone_marks(chip, ram or 8, disk, battery or 4000, camera, years, inch), **d["sources"][source]})
    for r in d["cars"]:
        name, land, price, source, body, fuel, seats, used, room, cheap, comfort, fun, status, easy = r
        found.append({"kind": "car", "land": land, "name": name, "price": price, "used": used, "parts": {"body": body, "fuel": fuel, "seats": seats}, "marks": {"room": room, "cheap": cheap, "comfort": comfort, "fun": fun, "status": status, "easy": easy}, **d["sources"][source]})
    return found


def collect(fetch=read, old=None, today=None, say=print, shops=("compumarts.com", "kimostore.net", "yeppon.it", "dream2000.com")):
    today, old, items = (today or date.today()).isoformat(), old or {"items": []}, by_hand()

    def one(shop):
        try:
            return shop, {"yeppon.it": yeppon, "dream2000.com": dream2000}[shop](today, fetch) if shop in ("yeppon.it", "dream2000.com") else from_shop(shop, feed(shop, fetch), today)
        except Exception as problem:
            say(f"{shop}: no answer ({problem}), so I keep the old prices")
            return shop, []
    with ThreadPoolExecutor(4) as team:
        for shop, found in team.map(one, shops):
            items += found or [x for x in old["items"] if x.get("shop") == shop]
    for x in items:                                         # an old battery is weaker
        if x["used"] and x["kind"] != "car" and not x.get("aged"):
            x["aged"], x["marks"]["battery"] = 1, round(max(1, x["marks"]["battery"] - 1.5), 1)
    items = one_of_each(items)
    for n, x in enumerate(sorted(items, key=lambda x: (x["kind"], x["land"], x["price"]))):
        x["id"] = f"{x['kind'][0]}{x['land'].lower()}-" + re.sub(r"[^a-z0-9]+", "-", (x["name"] + " " + str(x["parts"].get("chip", ""))[:16] + " " + str(x["parts"].get("graphics", "")) + " " + str(x["parts"].get("ram", "")) + " " + str(x["parts"].get("disk", "")) + (" used" if x["used"] else "")).lower()).strip("-")
    seen = {}
    for x in items:                                         # the same name twice gets a number
        seen[x["id"]] = seen.get(x["id"], 0) + 1
        x["id"] += f"-{seen[x['id']]}" if seen[x["id"]] > 1 else ""
    return {"made": today, "items": sorted(items, key=lambda x: (x["kind"], x["land"], x["price"]))}


def save(data, file=HERE / "data.js"):
    fresh = Path(f"{file}.new")
    fresh.write_text("window.DATA = " + json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/").replace('},{"kind"', '},\n{"kind"') + ";\n", encoding="utf-8", newline="\n")
    fresh.replace(file)


def load(file=HERE / "data.js"):
    return json.loads(file.read_text(encoding="utf-8").removeprefix("window.DATA = ").rstrip().removesuffix(";")) if file.exists() else None


if __name__ == "__main__":
    fresh = collect(old=load())
    save(fresh)
    print(len(fresh["items"]), {f"{k} {l}": sum(x["kind"] == k and x["land"] == l for x in fresh["items"]) for k in ("laptop", "phone", "car") for l in ("IT", "EG")})
