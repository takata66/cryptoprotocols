#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import itertools

# Шифртекст из задания (output2.txt)
CIPHERTEXT_INT = int(
    "58103551549343228842179080321449360013591829087119069335322006885554051384510125469207375751567753676599969546359153452531457543384796275832055154709501075621624627371220003749689893923356667146750434314417082085"
)

# Таблицы замен (S-Box)
SUBSTITUTION_TABLE = [0xC, 0x5, 0x6, 0xB, 0x9, 0x0, 0xA, 0xD, 0x3, 0xE, 0xF, 0x8, 0x4, 0x7, 0x1, 0x2]
INVERSE_SUBSTITUTION_TABLE = [0x5, 0xE, 0xF, 0x8, 0xC, 0x1, 0x2, 0xD, 0xB, 0x4, 0x6, 0x3, 0x0, 0x7, 0x9, 0xA]

def str2num(text_str):
    value = 0
    for char in text_str:
        value = value * 256 + ord(char)
    return value

def num2str(number):
    chars = []
    while number > 0:
        chars.append(chr(number & 0xFF))
        number >>= 8
    return "".join(chars[::-1])

def apply_sbox(block_val):
    """Применение S-Box к 64-битному блоку."""
    result = 0
    for i in range(16):
        # Извлекаем 4 бита, заменяем и помещаем в результат
        shift_amount = (15 - i) * 4
        nibble = (block_val >> shift_amount) & 0xF
        substituted = SUBSTITUTION_TABLE[nibble]
        result = (result << 4) | substituted
    return result

def apply_inv_sbox(block_val):
    """Обратное преобразование S-Box."""
    result = 0
    for i in range(16):
        shift_amount = (15 - i) * 4
        nibble = (block_val >> shift_amount) & 0xF
        restored = INVERSE_SUBSTITUTION_TABLE[nibble]
        result = (result << 4) | restored
    return result

def decrypt_single_block(block, key):
    """Дешифровка одного блока (16 раундов)."""
    temp = block
    for _ in range(16):
        temp = apply_inv_sbox(temp)
        temp ^= key
    return temp

def get_nibble(value, index):
    """Получение 4-битного фрагмента по индексу (0..15)."""
    shift = (15 - index) * 4
    return (value >> shift) & 0xF

def simulate_nibble_encrypt(plaintext_nibble, key_nibble):
    """
    Симуляция шифрования одного ниббла.
    Т.к. нет P-слоя, нибблы не смешиваются.
    x_new = SBox(x_old ^ k)
    Повторяется 16 раз.
    """
    current = plaintext_nibble
    for _ in range(16):
        current = SUBSTITUTION_TABLE[(current ^ key_nibble) & 0xF]
    return current

def main():
    # Разбиваем шифртекст на блоки по 64 бита
    temp_cipher = CIPHERTEXT_INT
    cipher_blocks = []
    while temp_cipher > 0:
        cipher_blocks.append(temp_cipher & ((1 << 64) - 1))
        temp_cipher >>= 64
    cipher_blocks = cipher_blocks[::-1]

    # Известная часть открытого текста (первый блок)
    known_prefix = "present{"
    first_block_plain = str2num(known_prefix)
    first_block_cipher = cipher_blocks[0]

    print("Анализ первого блока для восстановления ключа...")
    
    # Восстанавливаем ключ по частям (по 4 бита)
    key_nibble_candidates = []
    
    for i in range(16):
        p_nib = get_nibble(first_block_plain, i)
        c_nib = get_nibble(first_block_cipher, i)
        
        possible_k = []
        # Перебираем все возможные значения 4-битного ключа (0..15)
        for k in range(16):
            if simulate_nibble_encrypt(p_nib, k) == c_nib:
                possible_k.append(k)
        
        key_nibble_candidates.append(possible_k)

    print(f"Кандидаты для частей ключа найдены. Перебор комбинаций...")

    # Генерируем полные ключи из кандидатов
    for key_parts in itertools.product(*key_nibble_candidates):
        # Собираем 64-битный ключ
        full_key = 0
        for part in key_parts:
            full_key = (full_key << 4) | part
            
        # Пробуем расшифровать всё сообщение
        decrypted_blocks = []
        for blk in cipher_blocks:
            decrypted_blocks.append(decrypt_single_block(blk, full_key))
            
        # Собираем блоки в одно число
        full_msg_int = 0
        for db in decrypted_blocks:
            full_msg_int = (full_msg_int << 64) | db
            
        try:
            message_str = num2str(full_msg_int)
            
            # Проверка на корректность (наличие известных частей)
            if message_str.startswith("present{") and "}_just_for_test_" in message_str:
                print(f"\nУспех! Ключ найден: 0x{full_key:016X}")
                print(f"Расшифрованное сообщение: {message_str}")
                
                # Извлечение флага
                start_idx = len("present{")
                end_idx = message_str.find("}_just_for_test_")
                flag_content = message_str[start_idx:end_idx]
                
                print(f"\nФлаг: {flag_content}")
                
                # Сохраняем флаг в файл
                with open("flag.txt", "w") as f:
                    f.write(flag_content)
                return
                
        except Exception:
            continue

    print("Ключ не найден.")

if __name__ == "__main__":
    main()
