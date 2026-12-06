def calculate_final_price(price: float, discount_percent: float, is_vip: bool = False) -> float:
    """
    Рассчитывает итоговую стоимость товара с учётом базовой скидки и VIP-статуса.
    VIP-клиенты получают дополнительные 5% скидки поверх основной.
    Максимальная суммарная скидка не может превышать 80%.
    """
    if price < 0:
        raise ValueError("Цена не может быть отрицательной")
    if not (0 <= discount_percent <= 100):
        raise ValueError("Скидка должна быть в диапазоне от 0 до 100%")

    total_discount = discount_percent + (5.0 if is_vip else 0.0)
    total_discount = min(total_discount, 80.0)
    final_price = price * (1 - total_discount / 100)
    return round(final_price, 2)
