import pytest
from sample_app.discount import calculate_final_price


@pytest.mark.parametrize(
    "price, discount_percent, is_vip, expected",
    [
        # 1. Базовые случаи без VIP
        (100.0, 0.0, False, 100.0),    # Нулевая скидка
        (100.0, 10.0, False, 90.0),    # Обычная скидка 10%
        (100.0, 50.0, False, 50.0),    # Скидка 50%
        (100.0, 80.0, False, 20.0),    # Скидка 80% (максимальная по лимиту функции)
        (0.0, 15.0, False, 0.0),       # Нулевая цена с ненулевой скидкой
        
        # 2. Случаи с VIP-статусом (дополнительные 5%)
        (100.0, 0.0, True, 95.0),      # Только VIP скидка 5%
        (100.0, 10.0, True, 85.0),     # 10% + 5% VIP = 15%
        (250.50, 20.0, True, 187.88),  # Дробная цена, проверка округления до 2 знаков
        
        # 3. Ограничение максимальной суммарной скидки (80%)
        (100.0, 80.0, True, 20.0),     # 80% + 5% VIP ограничивается до 80%
        (100.0, 95.0, True, 20.0),     # Огромная скидка ограничивается до 80%
        (100.0, 100.0, False, 20.0),   # 100% скидки также обрезается до максимальных 80% по логике кода
    ],
    ids=[
        "zero_discount_regular",
        "standard_discount_10",
        "half_discount_50",
        "max_capped_discount_80",
        "zero_price",
        "vip_only_5",
        "vip_with_discount_15",
        "fractional_price_rounding",
        "vip_capped_at_80",
        "over_max_discount_capped",
        "discount_100_capped_at_80",
    ]
)
def test_calculate_final_price_success(price, discount_percent, is_vip, expected):
    """Проверка успешного расчёта финальной цены для различных комбинаций."""
    assert calculate_final_price(price, discount_percent, is_vip) == expected


@pytest.mark.parametrize(
    "price, discount_percent, is_vip, error_msg",
    [
        (-0.01, 10.0, False, "Цена не может быть отрицательной"),
        (-100.0, 0.0, True, "Цена не может быть отрицательной"),
        (100.0, -0.01, False, "Скидка должна быть в диапазоне от 0 до 100%"),
        (100.0, 100.01, False, "Скидка должна быть в диапазоне от 0 до 100%"),
        (50.0, -50.0, True, "Скидка должна быть в диапазоне от 0 до 100%"),
    ],
    ids=[
        "negative_price_slight",
        "negative_price_large",
        "negative_discount",
        "discount_over_100",
        "negative_discount_vip",
    ]
)
def test_calculate_final_price_validation_errors(price, discount_percent, is_vip, error_msg):
    """Проверка выброса исключения ValueError при некорректных входных данных."""
    with pytest.raises(ValueError) as exc_info:
        calculate_final_price(price, discount_percent, is_vip)
    assert str(exc_info.value) == error_msg
