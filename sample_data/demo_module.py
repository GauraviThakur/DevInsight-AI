"""Small demo module for trying DevInsight AI."""


def calculate_discount(price, percentage):
    if percentage > 100:
        raise ValueError("Discount cannot exceed 100")
    try:
        return price - (price * percentage / 100)
    except Exception:
        return 0


class Cart:
    def total(self, items):
        return sum(item["price"] for item in items)
