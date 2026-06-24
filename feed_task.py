"""Product YML feed generation for Yandex Direct.

Built on ElementTree rather than string concatenation: it escapes text for
free, so untrusted values like product names can't break the document.
"""

from datetime import datetime
from decimal import Decimal, InvalidOperation
import xml.etree.ElementTree as ET


CATEGORIES = [
    {
        "id": 1,
        "name": "Чай",
        "is_active": True,
    },
    {
        "id": 2,
        "name": "Посуда",
        "is_active": True,
    },
    {
        "id": 3,
        "name": "Подарочные наборы",
        "is_active": False,
    },
]

PRODUCTS = [
    {
        "id": 101,
        "name": 'Чай "Лес & травы" <сбор №1>',
        "slug": "les-i-travy",
        "category_id": 1,
        "price": "490.00",
        "old_price": "590.00",
        "stock": 12,
        "description": "Вкус: мята & чабрец > классический чай",
        "image_url": "https://example.test/media/tea-101.jpg",
        "is_active": True,
    },
    {
        "id": 102,
        "name": "Чайник стеклянный",
        "slug": "glass-teapot",
        "category_id": 2,
        "price": "1500.00",
        "old_price": "1400.00",
        "stock": 0,
        "description": "Стеклянный чайник объёмом 800 мл",
        "image_url": "https://example.test/media/teapot-102.jpg",
        "is_active": True,
    },
    {
        "id": 103,
        "name": "Скрытый товар",
        "slug": "hidden-product",
        "category_id": 1,
        "price": "350.00",
        "old_price": None,
        "stock": 5,
        "description": "Товар отключён администратором",
        "image_url": "https://example.test/media/product-103.jpg",
        "is_active": False,
    },
    {
        "id": 104,
        "name": "Пробник чая",
        "slug": "tea-sample",
        "category_id": 1,
        "price": "0.00",
        "old_price": None,
        "stock": 30,
        "description": "Бесплатный пробник",
        "image_url": "https://example.test/media/product-104.jpg",
        "is_active": True,
    },
    {
        "id": 105,
        "name": "Чашка фарфоровая",
        "slug": "porcelain-cup",
        "category_id": 2,
        "price": "700.00",
        "old_price": "900.00",
        "stock": 4,
        "description": "Фарфоровая чашка",
        "image_url": None,
        "is_active": True,
    },
    {
        "id": 106,
        "name": "Подарочный набор",
        "slug": "gift-set",
        "category_id": 3,
        "price": "2500.00",
        "old_price": "3000.00",
        "stock": 2,
        "description": "Товар находится в неактивной категории",
        "image_url": "https://example.test/media/product-106.jpg",
        "is_active": True,
    },
    {
        "id": 107,
        "name": "Чай улун молочный",
        "slug": "milk-oolong",
        "category_id": 1,
        "price": "700.50",
        "old_price": None,
        "stock": 3,
        "description": "",
        "image_url": "https://example.test/media/product-107.jpg",
        "is_active": True,
    },
]


SHOP_URL = "https://example.test"


def _parse_price(value):
    """Parse a price into Decimal, returning None for missing/garbage input."""
    if value is None:
        return None
    try:
        return Decimal(str(value))
    except (InvalidOperation, ValueError, TypeError):
        return None


def _format_price(price):
    """Money with a dot separator and two decimals: 490.00, 700.50."""
    return f"{price.quantize(Decimal('0.01'))}"


def _has_valid_image(image_url):
    return isinstance(image_url, str) and image_url.startswith(("http://", "https://"))


def _is_valid_product(product, active_category_ids):
    """A product makes it into the feed only if every condition below holds."""
    if not product.get("is_active"):
        return False
    if product.get("category_id") not in active_category_ids:
        return False
    if not (product.get("name") or "").strip():
        return False
    price = _parse_price(product.get("price"))
    if price is None or price <= 0:
        return False
    if not _has_valid_image(product.get("image_url")):
        return False
    return True


def _append_offer(offers_el, product):
    """Render one validated product as an <offer> under offers_el."""
    price = _parse_price(product["price"])

    offer = ET.SubElement(
        offers_el,
        "offer",
        {
            "id": str(product["id"]),
            "available": "true" if product["stock"] > 0 else "false",
        },
    )

    ET.SubElement(offer, "url").text = f"{SHOP_URL}/products/{product['slug']}/"
    ET.SubElement(offer, "price").text = _format_price(price)

    # oldprice only makes sense as a discount, i.e. strictly above the current price.
    old_price = _parse_price(product.get("old_price"))
    if old_price is not None and old_price > price:
        ET.SubElement(offer, "oldprice").text = _format_price(old_price)

    ET.SubElement(offer, "currencyId").text = "RUB"
    ET.SubElement(offer, "categoryId").text = str(product["category_id"])
    ET.SubElement(offer, "picture").text = product["image_url"]
    ET.SubElement(offer, "name").text = product["name"]

    if (product.get("description") or "").strip():
        ET.SubElement(offer, "description").text = product["description"]


def build_yml(products, categories, generated_at):
    """Build the YML catalog and return it as a parseable XML string.

    products and categories are read-only; generated_at is a datetime.
    """
    active_category_ids = {c["id"] for c in categories if c.get("is_active")}

    included = [p for p in products if _is_valid_product(p, active_category_ids)]
    included.sort(key=lambda p: p["id"])

    # Only emit categories that survive filtering, keeping their original order.
    used_category_ids = {p["category_id"] for p in included}
    used_categories = [c for c in categories if c["id"] in used_category_ids]

    root = ET.Element("yml_catalog", {"date": generated_at.strftime("%Y-%m-%d %H:%M")})
    shop = ET.SubElement(root, "shop")

    ET.SubElement(shop, "name").text = "Test Shop"
    ET.SubElement(shop, "company").text = "Test Company"
    ET.SubElement(shop, "url").text = SHOP_URL

    currencies = ET.SubElement(shop, "currencies")
    ET.SubElement(currencies, "currency", {"id": "RUB", "rate": "1"})

    categories_el = ET.SubElement(shop, "categories")
    for category in used_categories:
        cat_el = ET.SubElement(categories_el, "category", {"id": str(category["id"])})
        cat_el.text = category["name"]

    offers_el = ET.SubElement(shop, "offers")
    for product in included:
        _append_offer(offers_el, product)

    body = ET.tostring(root, encoding="unicode")
    # No encoding attr in the declaration on purpose: ET.fromstring() rejects a
    # str that declares one. UTF-8 is enforced where it matters, on the wire.
    return '<?xml version="1.0"?>' + body


if __name__ == "__main__":
    import sys

    result = build_yml(PRODUCTS, CATEGORIES, datetime(2026, 6, 18, 12, 0))
    # Bypass the console codepage so Cyrillic survives on Windows.
    sys.stdout.buffer.write(result.encode("utf-8") + b"\n")
