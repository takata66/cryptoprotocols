
from collections import deque
import hashlib

# Функция генерации элемента в поле Fp (из задания)
# Немного переименовали аргументы для уникальности
def get_generator(val, prime_mod, factors):
    curr = val
    hasher = hashlib.shake_256()
    # Вычисляем длину в байтах для hexdigest
    byte_len = (len(bin(prime_mod)) - 2) // 8 + 1
    
    while True:
        hex_str = hex(curr)[2:]
        # Добавляем ведущий ноль если нужно
        if len(hex_str) % 2 == 1:
            hex_str = "0" + hex_str
            
        hasher.update(bytes.fromhex(hex_str))
        # Получаем новое значение кандидата
        curr = int(hasher.hexdigest(byte_len), 16) % prime_mod
        
        # Пропускаем 0 и 1
        if curr == 0 or curr == 1:
            continue
            
        is_good = True
        for factor in factors:
            # Проверка порядка элемента (тест на примитивный корень)
            if pow(curr, (prime_mod - 1) // factor, prime_mod) == 1:
                is_good = False
                break
        
        if is_good:
            return curr

# Вычисляет вклад байта m в XOR-сумму
# V(m) = (g^m mod 257) - 1
def calculate_xor_value(byte_val):
    # Используем p=257 и фактор [2] как в задании Task2.py
    gen = get_generator(byte_val, 257, [2])
    return (pow(gen, byte_val, 257) - 1) % 257

# Поиск в ширину (BFS) для нахождения последовательности байтов,
# которая в сумме (XOR) даст целевое значение.
def find_xor_path(target_val, precomputed_table):
    # Массив для хранения истории переходов: state -> (prev_state, used_byte)
    # Используется для восстановления пути
    path_history = [None] * 256
    search_queue = deque()
    
    start_node = 0
    path_history[start_node] = (-1, None) # Начальное состояние
    search_queue.append(start_node)
    
    while search_queue:
        current_xor = search_queue.popleft()
        
        if current_xor == target_val:
            break
            
        # Пробуем добавить каждый возможный байт (0..255)
        for candidate_byte in range(256):
            # Вычисляем новое состояние XOR
            next_xor = current_xor ^ precomputed_table[candidate_byte]
            
            # Если мы еще не были в этом состоянии, добавляем в очередь
            if path_history[next_xor] is None:
                path_history[next_xor] = (current_xor, candidate_byte)
                search_queue.append(next_xor)
                
    # Восстанавливаем последовательность с конца к началу
    result_sequence = []
    curr = target_val
    
    while curr != 0:
        prev_val, byte_used = path_history[curr]
        result_sequence.append(byte_used)
        curr = prev_val
        
    return result_sequence

def run_solver():
    # Целевые байты хеша, которые нужно "обнулить"
    # Изначальный хеш: 01 23 45 67 89 ab cd ef
    target_hash = b"\x01\x23\x45\x67\x89\xab\xcd\xef"
    
    print("Предвычисление таблицы значений...")
    # Предварительно вычисляем таблицу всех возможных значений XOR для каждого байта
    xor_lookup = [calculate_xor_value(b) for b in range(256)]
    
    found_chains = []
    
    print("Поиск последовательностей для каждого байта...")
    # Для каждого из 8 байтов хеша ищем свою последовательность
    for idx in range(8):
        goal = target_hash[idx]
        chain = find_xor_path(goal, xor_lookup)
        found_chains.append(chain)
        
    # Находим самую длинную цепочку, чтобы выровнять остальные
    max_chain_length = max(len(c) for c in found_chains)
    
    final_message_parts = []
    
    # Собираем итоговое сообщение по блокам
    for step in range(max_chain_length):
        block_bytes = [0] * 8
        for byte_idx in range(8):
            # Если цепочка для этого байта еще не кончилась, берем значение
            # Иначе берем 0 (так как calculate_xor_value(0) == 0 и не влияет на XOR)
            if step < len(found_chains[byte_idx]):
                block_bytes[byte_idx] = found_chains[byte_idx][step]
        
        final_message_parts.append(bytes(block_bytes))
        
    full_message = b"".join(final_message_parts)
    
    print(f"Найдено сообщение (hex): {full_message.hex()}")
    
    # Сохраняем результат
    with open("solution_task2.txt", "wb") as f:
        f.write(full_message)

if __name__ == "__main__":
    run_solver()
