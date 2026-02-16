
from sys import argv

def int_to_string(n):
    res = ""
    while n > 0:
        res += chr(n % 256)
        n //= 256
    return res[::-1]

def inv_SBox_nibble(nibble):
    inv_s_block = [0x5, 0xE, 0xF, 0x8, 0xC, 0x1, 0x2, 0xD, 0xB, 0x4, 0x6, 0x3, 0x0, 0x7, 0x9, 0xA]
    return inv_s_block[nibble & 0xf]

def decrypt_nibble(c_nibble, k_nibble):
    x = c_nibble
    for _ in range(16):
        x = inv_SBox_nibble(x)
        x ^= k_nibble
    return x

def solve():
    key = 0x9a982085156a599e
    
    try:
        with open("output2.txt", "r") as f:
            c_int = int(f.read().strip())
    except FileNotFoundError:
        print("output2.txt not found")
        return

    block_size = 64
    blocks_c = []
    temp_c = c_int
    while temp_c > 0:
        blocks_c.append(temp_c & ((1<<block_size) - 1))
        temp_c >>= block_size
    blocks_c = blocks_c[::-1]
    
    decrypted_int = 0
    for block in blocks_c:
        dec_block = 0
        for i in range(16):
            shift = (15 - i) * 4
            c_nib = (block >> shift) & 0xf
            k_nib = (key >> shift) & 0xf
            m_nib = decrypt_nibble(c_nib, k_nib)
            dec_block |= (m_nib << shift)
        
        decrypted_int <<= block_size
        decrypted_int |= dec_block
        
    decrypted_msg = int_to_string(decrypted_int)
    print(f"Decrypted Message: {decrypted_msg}")
    
    # Extract flag
    # present{...}
    start = decrypted_msg.find("present{")
    end = decrypted_msg.find("}", start)
    if start != -1 and end != -1:
        print(f"Flag: {decrypted_msg[start:end+1]}")

if __name__ == "__main__":
    solve()
