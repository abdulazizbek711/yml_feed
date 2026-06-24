"""Tests for build_yml: run with `python -m unittest -v` (or `pytest -v`)."""

import unittest
import xml.etree.ElementTree as ET
from datetime import datetime

from feed_task import build_yml, CATEGORIES, PRODUCTS


GENERATED_AT = datetime(2026, 6, 18, 12, 0)


class BuildYmlTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.xml = build_yml(
            products=PRODUCTS,
            categories=CATEGORIES,
            generated_at=GENERATED_AT,
        )
        cls.root = ET.fromstring(cls.xml)
        cls.shop = cls.root.find("shop")

    def _offers(self):
        return self.shop.find("offers").findall("offer")

    def _offer(self, offer_id):
        for offer in self._offers():
            if offer.get("id") == str(offer_id):
                return offer
        return None

    def test_result_is_string(self):
        self.assertIsInstance(self.xml, str)

    def test_parses_without_exception(self):
        ET.fromstring(build_yml(PRODUCTS, CATEGORIES, GENERATED_AT))

    def test_root_element_is_yml_catalog(self):
        self.assertEqual(self.root.tag, "yml_catalog")

    def test_generation_date_format(self):
        self.assertEqual(self.root.get("date"), "2026-06-18 12:00")

    def test_included_offers_and_order(self):
        ids = [offer.get("id") for offer in self._offers()]
        self.assertEqual(ids, ["101", "102", "107"])

    def test_excluded_products_absent(self):
        ids = {offer.get("id") for offer in self._offers()}
        for excluded in ("103", "104", "105", "106"):
            self.assertNotIn(excluded, ids)

    def test_categories_used_only_once_in_order(self):
        cats = self.shop.find("categories").findall("category")
        self.assertEqual([c.get("id") for c in cats], ["1", "2"])
        self.assertEqual([c.text for c in cats], ["Чай", "Посуда"])

    def test_availability_values(self):
        self.assertEqual(self._offer(101).get("available"), "true")
        self.assertEqual(self._offer(102).get("available"), "false")
        self.assertEqual(self._offer(107).get("available"), "true")

    def test_prices_formatted_with_two_decimals(self):
        self.assertEqual(self._offer(101).find("price").text, "490.00")
        self.assertEqual(self._offer(102).find("price").text, "1500.00")
        self.assertEqual(self._offer(107).find("price").text, "700.50")

    def test_oldprice_only_when_strictly_greater(self):
        self.assertEqual(self._offer(101).find("oldprice").text, "590.00")
        self.assertIsNone(self._offer(102).find("oldprice"))  # 1400 < 1500, not a discount
        self.assertIsNone(self._offer(107).find("oldprice"))  # no old price

    def test_offer_contains_expected_children(self):
        offer = self._offer(101)
        self.assertEqual(
            offer.find("url").text, "https://example.test/products/les-i-travy/"
        )
        self.assertEqual(offer.find("currencyId").text, "RUB")
        self.assertEqual(offer.find("categoryId").text, "1")
        self.assertEqual(
            offer.find("picture").text, "https://example.test/media/tea-101.jpg"
        )

    def test_special_characters_preserved(self):
        # The whole point of using ElementTree: this string round-trips intact.
        name = self._offer(101).find("name")
        self.assertEqual(name.text, 'Чай "Лес & травы" <сбор №1>')

    def test_special_characters_in_description(self):
        desc = self._offer(101).find("description")
        self.assertEqual(desc.text, "Вкус: мята & чабрец > классический чай")

    def test_empty_description_omitted(self):
        self.assertIsNone(self._offer(107).find("description"))

    def test_source_data_not_mutated(self):
        import copy

        products_before = copy.deepcopy(PRODUCTS)
        categories_before = copy.deepcopy(CATEGORIES)
        build_yml(PRODUCTS, CATEGORIES, GENERATED_AT)
        self.assertEqual(PRODUCTS, products_before)
        self.assertEqual(CATEGORIES, categories_before)

    def test_block_order_in_shop(self):
        # YML requires currencies and categories before offers.
        tags = [child.tag for child in self.shop]
        self.assertLess(tags.index("currencies"), tags.index("offers"))
        self.assertLess(tags.index("categories"), tags.index("offers"))


if __name__ == "__main__":
    unittest.main(verbosity=2)
