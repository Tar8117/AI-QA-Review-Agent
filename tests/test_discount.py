import pytest
from sample_app.discount import calculate_final_price


def test_calculate_final_price_standard_discount():
    # Без VIP, базовая скидка 10% от 100.0
    assert calculate_final_price(100.0, 10.0, is_vip=False) == 90.0


def test_calculate_final_price_vip_discount():
    # VIP, скидка 10% + 5% = 15% от 100.0
    assert calculate_final_price(100.0, 10.0, is_vip=True) == 85.0


def test_calculate_final_price_zero_discount_non_vip():
    assert calculate_final_price(200.0, 0.0, is_vip=False) == 200.0


def test_calculate_final_price_zero_discount_vip():
    # 0% + 5% VIP = 5% скидка от 200.0 -> 200 * 0.95 = 190.0
    assert calculate_final_price(200.0, 0.0, is_vip=True) == 190.0


def test_calculate_final_price_max_discount_cap_non_vip():
    # Скидка 90% для не-VIP должна быть ограничена до 80%
    assert calculate_final_price(100.0, 90.0, is_vip=False) == 20.0


def test_calculate_final_price_max_discount_cap_vip():
    # Скидка 80% + 5% VIP = 85%, должна быть ограничена до 80%
    assert calculate_final_price(100.0, 80.0, is_vip=True) == 20.0


def test_calculate_final_price_exact_80_percent():
    # Ровно 80% суммарной скидки
    assert calculate_final_price(50.0, 75.0, is_vip=True) == 10.0


def test_calculate_final_price_rounding():
    # Проверка округления до 2 знаков после запятой
    # 33.33 с 10% скидкой = 29.997 -> 30.0 (или 29.997 раундятся до 30.0)
    # Давайте возьмем значение: 10.0 с 15% скидкой = 8.5
    # 10.12 с 15% скидкой = 8.602 -> 8.6
    assert calculate_final_price(10.12, 15.0, is_vip=False) == 8.6


@pytest.mark.parametrize("invalid_price", [-0.01, -100.0])
def test_calculate_final_price_negative_price_raises(invalid_price):
    with pytest.raises(ValueError, match="Цена не может быть отрицательной"):
        calculate_final_price(invalid_price, 10.0)


@pytest.mark.parametrize("invalid_discount", [-0.01, 100.01, 150.0])
def test_calculate_final_price_invalid_discount_raises(invalid_discount):
    with pytest.raises(ValueError, match="Скидка должна быть в диапазоне от 0 до 100%"):
        calculate_final_price(100.0, invalid_discount)
