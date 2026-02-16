import socket
import re
import random

def ext_gcd(a, b):
    if a == 0:
        return (b, 0, 1)
    else:
        gcd, x, y = ext_gcd(b % a, a)
    return (gcd, y - (b // a) * x, x)

def modinv(a, m):
    g, x, y = ext_gcd(a, m)
    if g != 1:
        raise Exception('modular inverse does not exist')
    else:
        return x % m

def is_prime(n, num_of_iter = 5):
    if n % 2 == 0: return n == 2
    t = n - 1
    s = 0
    while t % 2 == 0:
        t //= 2
        s += 1
    for _ in range(num_of_iter):
        a = random.randint(2, n - 2)
        if pow(a, t, n) == 1:
            continue
        i = 0
        while i < s:
            if pow(a, 2**i * t, n) == n-1:
                break
            i += 1
        if i == s:
            return False
    return True

def solve():
    host = "45.67.32.157"
    port = 61004

    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    s.connect((host, port))

    # Читаем начальный текст
    buffer = ""
    while "Generating strong prime number..." not in buffer:
        chunk = s.recv(1024).decode()
        if not chunk: break
        buffer += chunk
    print(buffer)

    p = None
    
    for i in range(100):
        # Читаем вопрос: "1/100: pow(x,a,q)=y\nx="
        while "x=" not in buffer:
            chunk = s.recv(1024).decode()
            if not chunk: break
            buffer += chunk
        
        # Парсим параметры
        match = re.search(r"(\d+)/100: pow\(x,(\d+),(\d+)\)=(\d+)", buffer)
        if not match:
            print("Error parsing question")
            print("Buffer:", buffer)
            break

        q_num = int(match.group(1))
        a = int(match.group(2))
        q = int(match.group(3))
        y = int(match.group(4))
        
        # Очищаем буфер до "x="
        idx = buffer.find("x=")
        if idx != -1:
            buffer = buffer[idx+2:]
        
        print(f"Round {q_num}: a={a}, q={q}, y={y}")

        # Находим p (один раз)
        if p is None:
            print("Finding p...")
            # q = f*p + 1 => p = (q-1)/f
            temp = q - 1
            found_p = False
            for f in range(2, 10000, 2):
                if temp % f == 0:
                    cand = temp // f
                    # Проверяем на простоту
                    if is_prime(cand):
                        p = cand
                        print(f"Found p: {p} (f={f})")
                        found_p = True
                        break
            if not found_p:
                print("Could not find p!")
                return

        # Решаем x^a = y mod q
        # x в подгруппе порядка p, работаем в экспоненте по модулю p
        # x = y^(a^-1 mod p) mod q
        
        try:
            d = modinv(a, p)
            x = pow(y, d, q)
            s.sendall(f"{x}\n".encode())
        except Exception as e:
            print(f"Error calculating x: {e}")
            return

    # Читаем флаг
    while "Here is flag" not in buffer:
        chunk = s.recv(1024).decode()
        if not chunk: break
        buffer += chunk
    
    print("--- Final Output ---")
    print(buffer)
    s.close()

if __name__ == "__main__":
    solve()
