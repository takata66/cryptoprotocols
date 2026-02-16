import socket, sys, re
class field:
    p = (1<<255) - 19
    def __init__(self, a): self.num = a % self.p
    def __add__(self,o): return field(self.num + (o.num if isinstance(o,field) else o))
    def __sub__(self,o): return field(self.num - (o.num if isinstance(o,field) else o))
    def __mul__(self,o): return field(self.num * (o.num if isinstance(o,field) else o))
    def __truediv__(self,o):
        inv = pow(o.num if isinstance(o,field) else o, -1, self.p)
        return field(self.num * inv)
    def __pow__(self,o): return field(pow(self.num,o,self.p))
    def __eq__(self,o): return self.num == (o.num if isinstance(o,field) else o)

def montgomery_double(A,P):
    xP,zP=P
    x2=(xP+zP)**2*(xP-zP)**2
    z2=xP*4*zP*((xP-zP)**2+(A+2)*xP*zP)
    if z2==0: return (field(1),field(0))
    return (x2,z2)

def montgomery_add(A,P,Q,PmQ):
    x=PmQ[1]*((P[0]-P[1])*(Q[0]+Q[1])+(P[0]+P[1])*(Q[0]-Q[1]))**2
    z=PmQ[0]*((P[0]-P[1])*(Q[0]+Q[1])-(P[0]+P[1])*(Q[0]-Q[1]))**2
    if z==0: return (field(1),field(0))
    return (x,z)

def montgomery_ladder(A,s,P):
    R0=P; R1=montgomery_double(A,P)
    for b in map(int,bin(s)[3:]):
        if b==0:
            R1=montgomery_add(A,R0,R1,P)
            R0=montgomery_double(A,R0)
        else:
            R0=montgomery_add(A,R0,R1,P)
            R1=montgomery_double(A,R1)
    return R0

A=field(486662)
P_order=(1<<252)+27742317777372353535851937790883648493

def point_to_token(T):
    return (T[0]/T[1]).num

def sqrt_mod(a):
    p=field.p
    if a%p==0: return 0
    x=pow(a,(p+3)//8,p)
    if (x*x-a)%p==0: return x
    i=pow(2,(p-1)//4,p)
    x=(x*i)%p
    if (x*x-a)%p==0: return x
    return None

def recv_until(s,substr):
    buf=b""
    while substr.encode() not in buf:
        chunk=s.recv(4096)
        if not chunk: break
        buf+=chunk
    print("<<RECV>>\n",buf.decode(errors='ignore'))
    return buf.decode(errors='ignore')

def sendline(s,line):
    print(">>SEND>>",line.strip())
    s.sendall((line+"\n").encode())

host=sys.argv[1]
port=int(sys.argv[2])

s = socket.create_connection((host,port),timeout=10)

recv_until(s,"Choose option:")

sendline(s,"H")
recv_until(s,"Choose option:")

sendline(s,"1")
data = recv_until(s,"Choose option:")
m=re.search(r"Your ID: (\d+)",data)
my_id=int(m.group(1))
print("[DEBUG] My ID =",my_id)

sendline(s,"2")
data = recv_until(s,"Choose option:")
m=re.search(r"Your token: ([0-9a-fA-F]+)",data)
token_hex=m.group(1)
token_int=int(token_hex,16)
print("[DEBUG] Token hex =",token_hex)
print("[DEBUG] Token int =",token_int)

# Восстановление точки T(x, y)
y = sqrt_mod(token_int)
print("[DEBUG] y recovered =",y)

T = (field(token_int), field(1))

# Найдём Q = ID^{-1} * T
id_inv = pow(my_id,-1,P_order)
print("[DEBUG] id_inv =",id_inv)

Q = montgomery_ladder(A, id_inv, T)
print("[DEBUG] Recovered projective Q =",Q)

# Подготовим 10 уникальных токенов
tokens={}
i=1
while len(tokens)<10:
    tok=point_to_token(montgomery_ladder(A,i,Q))
    if tok not in tokens.values():
        tokens[i]=tok
        print(f"[DEBUG] token for ID {i} = {hex(tok)}")
    i+=1

# Голосование
for vid,tok in tokens.items():
    sendline(s,"3")
    recv_until(s,"ID:")
    sendline(s,str(vid))
    recv_until(s,"Token:")
    sendline(s,hex(tok)[2:])
    resp=recv_until(s,"Choose option:")
    print("[VOTE RESULT]",resp)

# Печать флага
sendline(s,"4")
flag=recv_until(s,"Choose option:")
print("\n=== SERVER OUTPUT ===\n",flag)
s.close()
