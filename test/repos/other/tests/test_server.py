import unittest

from api.server import route


class RouteTest(unittest.TestCase):
    def test_products(self):
        self.assertEqual(route("/products"), (200, []))

    def test_unknown(self):
        self.assertEqual(route("/nope")[0], 404)
