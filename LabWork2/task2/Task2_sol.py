import socket
import random
import time

HOST = "45.67.32.157"
PORT = 61002

p = 89465071510451101439525273936168511846212445777253520237331698308678503116711043331239104245398349384731391438449504381987949833760932837924368752438143162361048734845462627807539672689912899366514724151681627526140457783428680216876840883532954892702870229862250931999278287416476058989043062146485407855403449
g = 19
y = 30647844200876100331623991677764594348659383358709862404464894077310947688115896216714514674906760959938561827369017433513737387934489781288052406713928150643508607078917491760907503970739687767052853991050484854135323701379976152486903452411422587364742080228378161530191689796166782879086137648697715795619364

inv_y = pow(y, -1, p)
challenges = [0, 1, 1, 0, 1]

def recv_all(sock, timeout=2.0):
    sock.settimeout(timeout)
    try:
        data = sock.recv(4096)
        return data.decode(errors='ignore')
    except socket.timeout:
        return ""
    except Exception as e:
        return f"<recv error: {e}>"

def send_line(sock, s):
    if not s.endswith("\n"):
        s = s + "\n"
    print("sending:", s.strip())
    sock.sendall(s.encode())

def main():
    try:
        with socket.create_connection((HOST, PORT), timeout=10) as s:
            print(recv_all(s))
            step = 0
            for ch in challenges:
                step += 1
                prompt = recv_all(s)
                print(prompt, end='')

                if ch == 0:
                    r = random.randrange(1, p-1)
                    C = pow(g, r, p)
                    # показываем C и r перед отправкой
                    print(f"[step {step}] challenge=0 (expect r). Chosen r = {r}")
                    print(f"[step {step}] computed C = g^r mod p = {C}")
                    send_line(s, str(C))
                    prompt = recv_all(s)
                    print(prompt, end='')
                    send_line(s, str(r))
                else:
                    s_val = random.randrange(1, p-1)
                    C = (pow(g, s_val, p) * inv_y) % p
                    print(f"[step {step}] challenge=1 (expect x+r). Chosen s = {s_val}")
                    print(f"[step {step}] computed C = g^s * y^-1 mod p = {C}")
                    send_line(s, str(C))
                    prompt = recv_all(s)
                    print(prompt, end='')
                    send_line(s, str(s_val))

                time.sleep(0.05)
                resp = recv_all(s)
                if resp:
                    print(resp, end='')
            final = recv_all(s, timeout=5.0)
            if final:
                print(final)
    except Exception as e:
        print("Error:", e)

if __name__ == "__main__":
    main()
