import socket
import random
import time
import re

# Параметры из Task2.py
p = 89465071510451101439525273936168511846212445777253520237331698308678503116711043331239104245398349384731391438449504381987949833760932837924368752438143162361048734845462627807539672689912899366514724151681627526140457783428680216876840883532954892702870229862250931999278287416476058989043062146485407855403449
g = 19
y = 30647844200876100331623991677764594348659383358709862404464894077310947688115896216714514674906760959938561827369017433513737387934489781288052406713928150643508607078917491760907503970739687767052853991050484854135323701379976152486903452411422587364742080228378161530191689796166782879086137648697715795619364

# Известная последовательность вызовов (из кода сервера)
challenges = [0, 1, 1, 0, 1]

def solve():
    host = "45.67.32.157"
    port = 61002

    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    s.connect((host, port))

    # Читаем приветствие
    print(s.recv(1024).decode())

    # Вычисляем обратный элемент y (нужен для подделки доказательства типа 1)
    y_inv = pow(y, -1, p)

    for i, challenge in enumerate(challenges):
        print(f"\n--- Round {i+1}, Expected Challenge: {challenge} ---")
        
        # Ждем приглашения "Choose C = ..."
        while True:
            data = s.recv(1024).decode()
            print(f"Server: {data.strip()}")
            if "Choose C" in data:
                break
        
        if challenge == 0:
            # Честное поведение (или эмуляция знания r)
            # Мы выбираем случайное r, отправляем C = g^r
            # Сервер попросит r, мы его отправим.
            r = random.randint(2, p-2)
            C = pow(g, r, p)
            print(f"Sending C = {C}")
            s.sendall(f"{C}\n".encode())
            
            # Ждем запроса "Give me r"
            resp = s.recv(1024).decode()
            print(f"Server: {resp.strip()}")
            
            print(f"Sending r = {r}")
            s.sendall(f"{r}\n".encode())
            
        else: # challenge == 1
            # Подделка доказательства (Forging)
            # Сервер попросит x + r. Мы не знаем x.
            # Но мы знаем, что проверка будет: g^(response) == C * y
            # Пусть response = s (случайное число).
            # Тогда нам нужно отправить такое C, чтобы g^s == C * y
            # Следовательно, C = g^s * y^(-1) mod p
            
            s_val = random.randint(2, p-2) # Это будет нашим ответом
            C = (pow(g, s_val, p) * y_inv) % p
            
            print(f"Forging C = {C}")
            s.sendall(f"{C}\n".encode())
            
            # Ждем запроса "Give me x+r"
            resp = s.recv(1024).decode()
            print(f"Server: {resp.strip()}")
            
            print(f"Sending forged response (s) = {s_val}")
            s.sendall(f"{s_val}\n".encode())

    # Получаем флаг
    final_response = s.recv(4096).decode()
    print("\n--- Final Response ---")
    print(final_response)
    s.close()

if __name__ == "__main__":
    solve()
