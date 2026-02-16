import socket
import re
import time

# --- Copied from Task3.py ---

#Расширенный алгоритм Евклида
def ext_gcd(a, b):
    if a == 0:
        return (b, 0, 1)
    else:
        gcd, x, y = ext_gcd(b % a, a)
    return (gcd, y - (b // a) * x, x)

#Класс для работы в конечном поле GF(p)
class field:
    p = (1<<255) - 19

    def __init__(self, a):
        self.num = a % self.p
    
    def __add__(self, other):
        if other.__class__ == field:
            return field(self.num + other.num) 
        else:
            return field(self.num + other)
        
    def __sub__(self, other):
        if other.__class__ == field:
            return field(self.num - other.num)
        else:
            return field(self.num - other)
        
    def __mul__(self, other):
        if other.__class__ == field:
            return field(self.num * other.num)
        else:
            return field(self.num * other)

    def __truediv__(self, other):
        if other.__class__ == field:
            return field(self.num * ext_gcd(other.num, self.p)[1])
        else:
            return field(self.num * ext_gcd(other, self.p)[1])

    def __pow__(self, other):
        return field(pow(self.num, other, self.p))
    
    def __eq__(self, other):
        if other.__class__ == field:
            return self.num % self.p == other.num % self.p
        else:
            return self.num % self.p == other % self.p

    def __ne__(self, other):
        if other.__class__ == field:
            return self.num % self.p != other.num % self.p
        else:
            return self.num % self.p != other % self.p

#Функции для работы с эллиптическими кривыми Монтгомери
#Умножение точки P на 2 для кривой с коэффициентом A
def montgomery_double(A, P):
    xP = P[0]
    zP = P[1]
    x2P = (xP + zP)**2 * (xP - zP)**2
    z2P = xP*4*zP*((xP - zP)**2 + (A+2) * xP * zP)
    if z2P == 0:
        return (field(1), field(0))
    return (x2P, z2P)

#Cложение точек P и Q (зная PmQ = P - Q) для кривой с коэффициентом A
def montgomery_add(A, P, Q, PmQ):
    xPpQ = PmQ[1] * ((P[0] - P[1])*(Q[0] + Q[1]) + (P[0] + P[1])*(Q[0] - Q[1]))**2
    zPpQ = PmQ[0] * ((P[0] - P[1])*(Q[0] + Q[1]) - (P[0] + P[1])*(Q[0] - Q[1]))**2
    if zPpQ == 0:
        return (field(1), field(0))
    return (xPpQ, zPpQ)

#Алгоритм Монтгомери для умножения точки P на число s для кривой с коэффициентом A
def montgomery_ladder(A, s, P):
    R0 = P
    R1 = montgomery_double(A, P)
    for b in [int(i) for i in bin(s)[3:]]:
        if b == 0:
            R1 = montgomery_add(A, R0, R1, P)
            R0 = montgomery_double(A, R0)
        else:
            R0 = montgomery_add(A, R0, R1, P)
            R1 = montgomery_double(A, R1)
    return R0

#Коэффициент кривой Монтгомери Curve25519
A = field(486662)

# --- Решение ---

def recv_until(s, delim):
    data = b""
    while not data.endswith(delim.encode()):
        chunk = s.recv(1)
        if not chunk: break
        data += chunk
    return data.decode()

def solve():
    host = "45.67.32.157"
    port = 61003

    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    s.connect((host, port))

    print(recv_until(s, "Choose option: "))

    # 1. Получаем свой ID
    s.sendall(b"1\n")
    resp = recv_until(s, "Choose option: ")
    print(resp)
    my_id = int(re.search(r"Your ID: (\d+)", resp).group(1))
    print(f"My ID: {my_id}")

    # 2. Получаем свой токен
    s.sendall(b"2\n")
    resp = recv_until(s, "Choose option: ")
    print(resp)
    my_token_hex = re.search(r"Your token: ([0-9a-f]+)", resp).group(1)
    my_token = int(my_token_hex, 16)
    print(f"My Token: {my_token_hex}")

    # 3. Голосуем своим токеном первый раз
    print("Voting with base token...")
    s.sendall(b"3\n")
    recv_until(s, "ID: ")
    s.sendall(f"{my_id}\n".encode())
    recv_until(s, "Token: ")
    s.sendall(f"{my_token_hex}\n".encode())
    print(recv_until(s, "Choose option: "))

    # 4. Подделываем еще 9 голосов
    # У нас есть точка R = (my_token, 1), которая соответствует my_id * Q
    # Мы можем вычислить k * R = (k * my_id) * Q
    
    base_point = (field(my_token), field(1))

    for k in range(2, 11):
        print(f"Forging vote {k}...")
        
        # Новый ID
        new_id = my_id * k
        
        # Новый токен: k * base_point
        # Примечание: montgomery_ladder вычисляет s * P
        new_point = montgomery_ladder(A, k, base_point)
        
        # Преобразуем обратно в аффинную x-координату
        new_token_field = new_point[0] / new_point[1]
        new_token = new_token_field.num
        new_token_hex = hex(new_token)[2:]
        
        # Отправляем голос
        s.sendall(b"3\n")
        recv_until(s, "ID: ")
        s.sendall(f"{new_id}\n".encode())
        recv_until(s, "Token: ")
        s.sendall(f"{new_token_hex}\n".encode())
        
        res = recv_until(s, "Choose option: ")
        if "Vote is counted" in res:
            print(f"Vote {k} accepted!")
        else:
            print(f"Vote {k} failed: {res}")

    # 5. Получаем флаг
    s.sendall(b"4\n")
    final_resp = recv_until(s, "Choose option: ") # Или пока не получим флаг
    print("--- Final Response ---")
    print(final_resp)
    
    s.close()

if __name__ == "__main__":
    solve()
