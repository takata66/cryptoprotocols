from task2.Task2 import my_hash
import os

def check():
    filename = "solution_task2.txt"
    if not os.path.exists(filename):
        print(f"File {filename} not found. Please run solve_task2.py first.")
        return

    with open(filename, "rb") as f:
        message = f.read()

    print(f"Read message from {filename}")
    print(f"Message (hex): {message.hex()}")
    
    # Calculate hash using the original function
    h = my_hash(message)
    
    print(f"Resulting Hash (hex): {h.hex()}")
    
    if h == b'\x00' * 8:
        print("Verification SUCCESS: The hash is all zeros.")
    else:
        print("Verification FAILED: The hash is NOT all zeros.")

if __name__ == "__main__":
    check()