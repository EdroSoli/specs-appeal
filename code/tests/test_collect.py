import json
from datetime import date

import pytest

import collect


def lap(title, price=50000, used=False):
    return collect.laptop(title, price, "https://example.org/x", "shop", used, "2026-12-23")


@pytest.mark.parametrize("title, parts", [
    ('Lenovo IdeaPad Slim 3 15IPH11 | Core Ultra 7 355, 16GB DDR5, 512GB SSD, 15.3" WUXGA, Windows 11', ("Core Ultra 7 355", "", 16, 512, 15.3)),
    ("ASUS TUF Gaming F16 FX608 – Intel Core i7-14650HX, RTX 5070 8GB GDDR7, 32GB DDR5, 1TB SSD, 16″ WUXGA 165Hz, DOS", ("Core i7-14650HX", "RTX 5070", 32, 1024, 16)),
    ("Dell Latitude 7490 Laptop (Intel Core i5-7300U - 8GB DDR4 - SSD 256GB - Intel HD Graphics - 14.0 Inch HD - Cam) Original Used", ("Core i5-7300U", "", 8, 256, 14)),
])
def test_parts_come_from_the_title(title, parts):
    x = lap(title)["parts"]
    assert (x["chip"], x["graphics"], x["ram"], x["disk"], x["inch"]) == parts


@pytest.mark.parametrize("title, price", [("Laptop stand 15.6 inch", 300), ("HP Laptop i5-1334U 8GB RAM 512GB SSD", 30000), ('Dell i7-1165G7 8GB RAM 512GB SSD 15.6"', 1), ("Samsung 16GB DDR5 Laptop RAM", 9000)])
def test_no_guessing_when_parts_are_missing(title, price):
    assert lap(title, price) is None


def test_better_parts_get_better_marks():
    m = lambda *a, **k: collect.laptop_marks(*a, **k)
    gamer, office, old = m("Core i7-14650HX", "RTX 5070", 32, 1024, 16), m("Core Ultra 7 258V", "Arc 140V", 16, 512, 14), m("Core i5-7300U", "", 8, 256, 14)
    assert gamer["game"] > 8 > office["game"] > old["game"] and office["battery"] > gamer["battery"] and office["carry"] > gamer["carry"] and gamer["speed"] > office["speed"] > old["speed"]
    cards = [collect.grade(c, collect.GRAPHICS) for c in ("RTX 5090", "RTX 5080", "RTX 5070 Ti", "RTX 5070", "RTX 5060", "RTX 5050", "RTX 4050", "RTX 3050", "RTX 2050")]
    assert cards == sorted(cards, reverse=True) and len(set(cards)) == len(cards)


def test_phone_page():
    item = {"title": "Samsung Galaxy A17 Dual SIM (128GB / 6GB Ram / 6.7 Inch / 5G)", "handle": "a17", "variants": [{"price": "15199.00"}], "body_html": "Main Camera: 50 MP, OIS 5 MP (Ultrawide) Selfie Camera: 13 MP OS: Android 15, Up to 6 Major OS Updates Chipset: Exynos 1330 (5 nm) CPU: Octa Battery Type: 5000 mAh"}
    x = collect.phone(item, "shop.example", "2026-12-23")
    assert x["name"] == "Samsung Galaxy A17" and x["parts"]["battery"] == 5000 and x["parts"]["years"] == 6 and x["url"] == "https://shop.example/products/a17" and x["marks"]["life"] > 8


def test_only_what_is_in_the_shop_and_only_once():
    p = lambda t, price, ok=True, kind="Laptops": {"title": t, "handle": "h", "product_type": kind, "variants": [{"price": price, "available": ok}]}
    a = "HP Victus 15 Gaming Laptop Core i5-13420H RTX 4050 6GB 16GB DDR5 512GB SSD 15.6 inch FHD"
    found = collect.one_of_each(collect.from_shop("s", [p(a + " Blue", "60000"), p(a + " Black", "58000"), p(a, "50000", ok=False), p("Mouse", "900", kind="Mice")], "2026-12-23"))
    assert [x["price"] for x in found] == [58000]


def test_closed_shop_keeps_the_old_prices():
    def broken(url): raise OSError("down")
    old = {"items": [{**lap('Acme One Laptop Core i5-1334U 8GB RAM 512GB SSD 15.6"'), "shop": "s1"}]}
    found = collect.collect(broken, old, date(2026, 12, 24), say=lambda _: None, shops=("s1",))
    assert sum(x.get("shop") == "s1" for x in found["items"]) == 1


def test_saved_data_is_complete():
    data = collect.load()
    assert len({x["id"] for x in data["items"]}) == len(data["items"]) > 200
    for x in data["items"]:
        assert x["price"] > 0 and x["url"].startswith("https://") and x["shop"] and date.fromisoformat(x["day"]) and all(0 <= v <= 10 for v in x["marks"].values()), x["id"]
        assert (100 <= x["price"] <= 200000) if x["land"] == "IT" else (4000 <= x["price"] <= 10_000_000), x["id"]
    for kind in ("laptop", "phone", "car"):
        for land in ("IT", "EG"):
            assert sum(x["kind"] == kind and x["land"] == land for x in data["items"]) >= 12
