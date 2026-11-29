# Logan Jenkins
# CSC 138 Section 1
# 11/25/2025
# Client-side code for a basic chat application


# import socket programming library
import sys
import socket
# import thread module
import threading

import re
import os
import base64
import hashlib

from cryptography.hazmat.primitives.asymmetric import rsa, padding, utils
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

OAEP = padding.OAEP(
    mgf=padding.MGF1(algorithm=hashes.SHA256()),
    algorithm=hashes.SHA256(),
    label=None,
)
PSS = padding.PSS(
    mgf=padding.MGF1(hashes.SHA256()),
    salt_length=padding.PSS.MAX_LENGTH,
)

def b64(data: bytes) -> str:
    """Show bytes as readable base64 text (shortened if long)."""
    s = base64.b64encode(data).decode()
    return s if len(s) <= 60 else s[:60] + "..."

def generate_keypair(name: str, password: bytes):
    """Create an RSA key pair, save it to PEM files, return (private, public)."""
    private_key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    public_key = private_key.public_key()

    with open(f"{name}_private.pem", "wb") as f:
        f.write(private_key.private_bytes(
            encoding=serialization.Encoding.PEM,
            format=serialization.PrivateFormat.PKCS8,
            encryption_algorithm=serialization.BestAvailableEncryption(password),
        ))
    with open(f"{name}_public.pem", "wb") as f:
        f.write(public_key.public_bytes(
            encoding=serialization.Encoding.PEM,
            format=serialization.PublicFormat.SubjectPublicKeyInfo,
        ))
    print(f"  Created {name}_private.pem and {name}_public.pem")
    return private_key, public_key

def sender_encrypt_and_sign(message: str, receiver_public_key, sender_private_key):
    print("\n========== SENDER (User A) ==========")
    data = message.encode("utf-8")

    # 1. AES key + encrypt message
    aes_key = AESGCM.generate_key(bit_length=256)
    nonce = os.urandom(12)
    ciphertext = AESGCM(aes_key).encrypt(nonce, data, None)
    print(f"[1] AES-256 key generated : {b64(aes_key)}")
    print(f"[2] Encrypted message     : {b64(ciphertext)}")

    # 2. Encrypt AES key with receiver's public key
    encrypted_aes_key = receiver_public_key.encrypt(aes_key, OAEP)
    print(f"[3] AES key encrypted with User B's public key: {b64(encrypted_aes_key)}")

    # 3. Hash the message
    digest = hashlib.sha256(data).digest()
    print(f"[4] SHA-256 hash of message: {digest.hex()}")

    # 4. Sign the hash with sender's private key
    signature = sender_private_key.sign(
        digest, PSS, utils.Prehashed(hashes.SHA256())
    )
    print(f"[5] Signature (User A's private key): {b64(signature)}")

    # This bundle is what would be "sent" to User B
    return {
        "encrypted_aes_key": encrypted_aes_key,
        "nonce": nonce,
        "ciphertext": ciphertext,
        "signature": signature,
    }

def gather_credentials():
    # Displays the initial message and sends the response to the server
    print(f"Connected to {host}:{port}.")
    username = ""
    password = ""
    
    while True:
        if not re.search(r"^[a-zA-Z0-9]{3,10}$", username):
            username = input("Please enter your username. (3-10 Characters)")
            continue
        if not re.search(r"^[a-zA-Z0-9]{8,16}$", password):
            password = input("Please enter your password. (8-16 Characters)")
            continue
        break

    print("Generating Key Pair...")

    privateKey, publicKey = generate_keypair(username, password.encode())
    
    registerMessage = base64.b64encode(f"JOIN {username} {password}".encode())

    return registerMessage, privateKey, publicKey
# Function that listens for incoming messages from the server and displays them
def listen(serv_sock):
    # Checks for timeout
    try:
        # Prints data recieved 
        while True:
            data = serv_sock.recv(1024)
            # If the data QUIT is recieved, breaks
            if data.decode() == "QUIT":
                break
            print(data.decode())
    # On timeout
    except OSError:
        # Informs the client they've timed out and returns
        print(f"Connection ended due to inactivity for 60 seconds \nGoodbye.")
        return
        
def speak(serv_sock):
    # Checks for timeout
    try:
        # Continuously scans for user input and sends it to the server
        while True:
            message = input()
            serv_sock.send(message.encode())
            # If QUIT is sent, breaks
            if message.upper() == "QUIT":
                break
    # On timeout returns
    except OSError:
        return

# Main function
def main():
    # Checks for correct number of arguments
    if len(sys.argv)!=3:	
        print("Usage: python client.py <server_ip> <server_port>")
        sys.exit(1)
        
    host = sys.argv[1]
    # Define the port on which you want to connect
    port = int(sys.argv[2])
    # Creates the socket
    serv_sock = socket.socket(socket.AF_INET,socket.SOCK_STREAM)
    # Sets the timeout time
    serv_sock.settimeout(60)

    try:
        # connect to server on local computer
        serv_sock.connect((host,port))
    except ConnectionError:
        print("Could not connect to server!")
        sys.exit()

    # Displays the initial message and sends the response to the server
    print(f"Connected to {host}:{port}.")

    registerMessage, privateKey, publicKey = gather_credentials()
    
    serv_sock.send()
    
    # Creates 2 threads, one to listen for user input and send it to the server and one to listen for server messages and display them
    t1 = threading.Thread(target = listen, args=(serv_sock,))
    t2 = threading.Thread(target = speak, args=(serv_sock,))

    # Start both threads
    t1.start()
    t2.start()

    # Wait for the listening thread to finish
    t1.join()
   
    # close the connection
    serv_sock.close()
 
if __name__ == '__main__':
  main()
