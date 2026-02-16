def integer_cbrt(n):
    if n < 0:
        raise ValueError
    if n == 0:
        return 0
    
    b = n.bit_length()
    x = 1 << (b // 3 + 1)
    
    while True:
        y = (2 * x + n // (x * x)) // 3
        if y >= x:
            return x
        x = y

def int_to_string(n):
    res = ""
    while n > 0:
        res += chr(n % 256)
        n //= 256
    return res[::-1]

def solve():
    try:
        with open("output.txt", "r") as f:
            lines = f.readlines()
            N = int(lines[0].split("=")[1].strip())
            c = int(lines[1].split("=")[1].strip())
    except FileNotFoundError:
        print("output.txt not found")
        return

    x = integer_cbrt(N)
    # Refine x
    while (x+1)**3 <= N:
        x += 1
    
    p = x
    while True:
        if N % p == 0:
            break
        p -= 1
        if x - p > 100000: 
            print("Could not find p within reasonable range")
            return

    q = N // p
    print(f"Found p: {p}")
    print(f"Found q: {q}")
    
    phi = (p - 1) * (q - 1)
    e = 65537
    
    d = pow(e, -1, phi)
    
    m = pow(c, d, N)
    
    message = int_to_string(m)
    print(f"Decrypted message: {message}")

if __name__ == "__main__":
    solve()
