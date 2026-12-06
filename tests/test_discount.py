import pytest
from sample_app.discount import calculate_final_price


@pytest.mark.parametrize(
    "price, discount_percent, is_vip, expected",
    [
        # Базовые случаи без скидки и VIP
        (100.0, 0.0, False, 100.0),
        (100.0, 0.0, True, 95.0),  # VIP дает +5%
        # Обычная скидка
        (200.0, 10.0, False, 180.0),
        (200.0, 10.0, True, 170.0),  # 10% + 5% = 15% -> 200 * 0.85 = 170.0
        # Граничные значения скидки
        (100.0, 100.0, False, 20.0),  # 100% скидка обрезается до 80% (по правилу макс 80%)
        (100.0, 100.0, True, 20.0),   # 100% + VIP обрезается до 80% -> 20.0
        (50.0, 75.0, True, 10.0),     # 75% + 5% = 80% -> 50 * 0.20 = 10.0
        (50.0, 76.0, True, 10.0),     # 76% + 5% = 81% -> ограничивается до 80% -> 10.0
        # Округление результата (333.33 * (1 - 33.33 / 100) = 222.2333333 -> 222.23)
        (333.33, 33.33, False, 222.23),
    ]
)
def test_calculate_final_price_success(price, discount_percent, is_vip, expected):
    assert calculate_final_price(price, discount_percent, is_vip) == expected


@pytest.mark.parametrize(
    "price, discount_percent, is_vip, match_message",
    [
        (-1.0, 10.0, False, "Цена не может быть отрицательной"),
        (-0.01, 0.0, True, "Цена не может быть отрицательной"),
        (100.0, -0.1, False, "Скидка должна быть в диапазоне от 0 до 100%"),
        (100.0, 100.1, False, "Скидка должна быть в диапазоне от 0 до 100%"),
    ]
)
def test_calculate_final_price_raises(price, discount_percent, is_vip, match_message):
    with pytest.raises(ValueError, match=match_message):
        calculate_final_price(price, discount_percent, is_vip)
