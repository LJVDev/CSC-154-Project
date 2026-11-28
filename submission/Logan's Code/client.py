# Logan Jenkins
# CSC 154
# 11/28/2026
# Client-side code for a secure chat application


# import socket programming library
import sys
import socket
# import thread module
import threading

import os
import base64
import hashlib

from cryptography.hazmat.primitives.asymmetric import rsa, padding, utils
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.exceptions import InvalidSignature, InvalidTag

import json

# ---------- helpers ----------
def b64(data: bytes) -> str:
    """Show bytes as readable base64 text (shortened if long)."""
    s = base64.b64encode(data).decode()
    return s if len(s) <= 60 else s[:60] + "..."


OAEP = padding.OAEP(
    mgf=padding.MGF1(algorithm=hashes.SHA256()),
    algorithm=hashes.SHA256(),
    label=None,
)
PSS = padding.PSS(
    mgf=padding.MGF1(hashes.SHA256()),
    salt_length=padding.PSS.MAX_LENGTH,
)

# ---------- key setup ----------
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

# Message Format
message = {
    "header": {
        "type": "",
        "sender": "",
        "recipient": "",
    },
    "encrypted_aes_key": "",
    "nonce": "",
    "ciphertext": "",
    "signature": "",
}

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
            data = input()
            command = str(data)[:4].upper()
            if command.upper() == "MESG":
                #print("Message")
                toSend = json.dumps(message).encode()
                serv_sock.send(toSend)
                reply = serv_sock.recv(1024)
                print(reply.decode())
            elif command.upper() == "LIST":
                print("List")
            elif command.upper() == "QUIT":
                break
            else:
                print(f"Unknown Command. Acceptable Commands: \nMESG\nLIST\nQUIT\n")

            #serv_sock.send(message.encode())
            # If QUIT is sent, breaks
    # On timeout returns
    except OSError:
        return

def sendMessage(command, extra):
    print("send")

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
    
    # connect to server on local computer
    serv_sock.connect((host,port))

    print("Please Select a Username: ")
    username = input()
    speak(serv_sock);

    """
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

    # connect to server on local computer
    serv_sock.connect((host,port))

    # Displays the initial message and sends the response to the server
    message = input("Enter JOIN followed by your username: ")
    serv_sock.send(message.encode())
    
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
    """

if __name__ == "__main__":
    main()
