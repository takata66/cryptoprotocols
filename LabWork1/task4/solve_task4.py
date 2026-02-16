#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
Решение задачи Task 4: Восстановление флага, зашифрованного с помощью CSIDH.
Атака основана на утечке промежуточных точек, использованных при вычислении изогений.
"""

def str2int(s):
    """Преобразование строки в целое число."""
    res = 0
    for c in s:
        res = res * 256 + ord(c)
    return res

def int2str(n):
    """Преобразование целого числа в строку."""
    res = ""
    while n > 0:
        res += chr(n % 256)
        n //= 256
    return res[::-1]

def product(arr):
    """Произведение элементов списка."""
    res = 1
    for el in arr:
        res = el * res
    return res

def summation(arr):
    """Сумма элементов списка."""
    res = 0
    for el in arr:
        res = el + res
    return res

def extended_gcd(a, b):
    """Расширенный алгоритм Евклида."""
    if a == 0:
        return (b, 0, 1)
    else:
        gcd, x, y = extended_gcd(b % a, a)
    return (gcd, y - (b // a) * x, x)

class FiniteFieldElement:
    """Класс для работы с элементами конечного поля GF(p)."""
    # Большое простое число p = 4 * l_1 * ... * l_n - 1
    MODULUS = 5326738796327623094747867617954605554069371494832722337612446642054009560026576537626892113026381253624626941643949444792662881241621373288942880288065659

    def __init__(self, value):
        self.value = value % self.MODULUS

    def __add__(self, other):
        other_val = other.value if isinstance(other, FiniteFieldElement) else other
        return FiniteFieldElement(self.value + other_val)

    def __sub__(self, other):
        other_val = other.value if isinstance(other, FiniteFieldElement) else other
        return FiniteFieldElement(self.value - other_val)

    def __mul__(self, other):
        other_val = other.value if isinstance(other, FiniteFieldElement) else other
        return FiniteFieldElement(self.value * other_val)

    def __truediv__(self, other):
        other_val = other.value if isinstance(other, FiniteFieldElement) else other
        inverse = extended_gcd(other_val, self.MODULUS)[1]
        return FiniteFieldElement(self.value * inverse)

    def __pow__(self, exponent):
        return FiniteFieldElement(pow(self.value, exponent, self.MODULUS))

    def __eq__(self, other):
        other_val = other.value if isinstance(other, FiniteFieldElement) else other
        return self.value % self.MODULUS == other_val % self.MODULUS

    def __repr__(self):
        return str(self.value)

# --- Операции с эллиптическими кривыми в форме Монтгомери ---

def curve_double(A, P):
    """Удвоение точки P на кривой с коэффициентом A."""
    xP, zP = P
    x2P = (xP + zP) ** 2 * (xP - zP) ** 2
    z2P = xP * 4 * zP * ((xP - zP) ** 2 + (A + 2) * xP * zP)
    if z2P.value == 0:
        return (FiniteFieldElement(1), FiniteFieldElement(0))
    return (x2P, z2P)

def curve_add(A, P, Q, PmQ):
    """Сложение точек P и Q (дифференциальное сложение)."""
    xPpQ = PmQ[1] * ((P[0] - P[1]) * (Q[0] + Q[1]) + (P[0] + P[1]) * (Q[0] - Q[1])) ** 2
    zPpQ = PmQ[0] * ((P[0] - P[1]) * (Q[0] + Q[1]) - (P[0] + P[1]) * (Q[0] - Q[1])) ** 2
    if zPpQ.value == 0:
        return (FiniteFieldElement(1), FiniteFieldElement(0))
    return (xPpQ, zPpQ)

def montgomery_ladder(A, scalar, P):
    """Лестница Монтгомери для вычисления scalar * P."""
    R0 = P
    R1 = curve_double(A, P)
    # Пропускаем старший бит '1' (bin(s)[3:])
    for bit in [int(i) for i in bin(scalar)[3:]]:
        if bit == 0:
            R1 = curve_add(A, R0, R1, P)
            R0 = curve_double(A, R0)
        else:
            R0 = curve_add(A, R0, R1, P)
            R1 = curve_double(A, R1)
    return R0

def generate_subgroup(A, P):
    """Генерация подгруппы, порожденной точкой P."""
    subgroup = [P, curve_double(A, P)]
    while subgroup[-1][1].value != 0:
        subgroup.append(curve_add(A, subgroup[-1], P, subgroup[-2]))
    return subgroup

def evaluate_isogeny(A, kernel_generator, Q):
    """Вычисление изогении и образа точки Q."""
    # Генерируем ядро изогении (исключая бесконечно удаленную точку)
    kernel = generate_subgroup(A, kernel_generator)[:-1]
    
    # Вычисляем новый коэффициент кривой A'
    prod_xz = product([pt[0] / pt[1] for pt in kernel])
    sum_diff = summation([pt[0] / pt[1] - pt[1] / pt[0] for pt in kernel])
    new_A = prod_xz * (A - sum_diff * 3)
    
    # Вычисляем образ точки Q (только x-координату)
    xQ_zQ = Q[0] / Q[1]
    kernel_term = product([(pt[0] / pt[1] * xQ_zQ - 1) / (xQ_zQ - pt[0] / pt[1]) for pt in kernel])
    new_xQ = xQ_zQ * kernel_term
    
    return new_A, (new_xQ, FiniteFieldElement(1))

# --- Данные задачи ---

SMALL_PRIMES = [
    3, 5, 7, 11, 13, 17, 19, 23, 29, 31, 37, 41, 43, 47, 53, 59, 61, 67, 71, 73, 79, 83, 89, 97, 101, 103,
    107, 109, 113, 127, 131, 137, 139, 149, 151, 157, 163, 167, 173, 179, 181, 191, 193, 197, 199, 211, 223,
    227, 229, 233, 239, 241, 251, 257, 263, 269, 271, 277, 281, 283, 293, 307, 311, 313, 317, 331, 337, 347,
    349, 353, 359, 367, 373, 587
]

ENCRYPTED_FLAG_INT = 3479471321001953002423905256519406413433825037007458615881760254608455405051330733641789845641456600201659876448793958581563279176512153464624363125939454

LEAKED_POINTS_X = [
    515575445711475621421747157550319134060983213765542179591845558017245759545762460401013373298056769772392360189769278923670409953029100948556259662870194,
    1197463118099895863049163885618314795739968455335236367430552922813623124654718734981344975393522680802235842391752965195927270903053380449644170497880539,
    528149992796209679558985078003709691521520142573721717423331624063988920785906686368404722864146122250683294470934169179054585280719849178124204840301164,
    2323152058316942156012424147713627107853916296193546801446577896316788012742649028510082939958398270802826923804163806918703593259382388889529002179883527,
    978180559179754442247824608016261910499976297648394077831750379147093820513565684063490748214170961177140721635842694351832177948812928031935169190001560,
    2194917545153371121322169864721747114723200762329281657028059998906741726926724786005181431359104186090971154775862356825772559710000143042057628443010684,
    1421628128112717414090321451144061208451523456741207661070348577611301731339384335427627329870296766414737934140107296027066866146810155140596373750238353,
    2640903790193589308900706225838193970395755017766118130677995625603442770007209113099650404583960010813991899136376144294322165790327091776167002547730542,
    4567503555315124950700726018393716692317648629916747005881517530187803643868006290921125550651153570586293597619994673874831683392554670013869140550270803,
    3036549183262361063796322527808399455562189679711626777127901515118078760070123114754628937828921232113843262602038944522547231752345262575218806601723752,
    1716122653106779715783502176842727531388175017876581174580633037917956254068046870213845531476396920663351662214515046011546607109873652761434513787287668
]

def solve():
    """Основная функция восстановления флага."""
    
    # Начинаем с базовой кривой E0: y^2 = x^3 + x (A = 0)
    current_A = FiniteFieldElement(0)
    
    print("[*] Начинаем восстановление пути изогений...")

    # Проходим по всем утекшим точкам
    for i, x_val in enumerate(LEAKED_POINTS_X):
        # Восстанавливаем точку Q = (x, 1)
        Q = (FiniteFieldElement(x_val), FiniteFieldElement(1))
        
        active_primes = []
        group_order = FiniteFieldElement.MODULUS + 1  # Порядок суперсингулярной кривой

        # Определяем, какие простые числа делят порядок точки Q
        # Если (p+1)/l * Q != Infinity, значит l входит в разложение порядка Q
        for l in SMALL_PRIMES:
            test_scalar = group_order // l
            check_pt = montgomery_ladder(current_A, test_scalar, Q)
            
            # Если z-координата не 0, точка не бесконечно удаленная
            if check_pt[1].value != 0:
                active_primes.append(l)

        print(f"    Точка {i+1}: найдено {len(active_primes)} активных простых чисел.")

        # Воспроизводим вычисление изогений для найденных простых чисел
        k_scalar = product(active_primes)
        current_Q = Q

        for l in active_primes:
            # Вычисляем ядро изогении R = (k/l) * Q
            factor = k_scalar // l
            R = montgomery_ladder(current_A, factor, current_Q)

            # Если ядро - бесконечно удаленная точка, пропускаем
            if R[1].value == 0:
                continue

            # Вычисляем новую кривую и отображаем точку Q на неё
            current_A, current_Q = evaluate_isogeny(current_A, R, current_Q)
            
            # Обновляем скаляр k
            k_scalar //= l

    print(f"[*] Конечный коэффициент кривой A: {current_A}")

    # Расшифровка флага: flag = enc_flag / A
    final_A = current_A
    enc_flag = FiniteFieldElement(ENCRYPTED_FLAG_INT)
    
    # Деление в поле (умножение на обратный элемент)
    decrypted_flag_field = enc_flag / final_A
    decrypted_flag_int = decrypted_flag_field.value

    try:
        flag_str = int2str(decrypted_flag_int)
        print(f"[*] УСПЕХ! Флаг восстановлен: {flag_str}")
        
        with open("flag.txt", "w") as f:
            f.write(flag_str)
            
    except Exception as e:
        print(f"[!] Ошибка при конвертации результата: {e}")

if __name__ == "__main__":
    solve()
