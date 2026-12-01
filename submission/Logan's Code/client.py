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
import signal
from datetime import datetime

from cryptography.hazmat.primitives.asymmetric import rsa, padding, utils
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.exceptions import InvalidSignature, InvalidTag

import json
import re

class Logger:
    #creates log file <logfile>, within <logdir>
    def __init__(self, logdir="./logs"):
        self._logfile = f"{(datetime.now()).strftime('%m-%d-%H-%M')}.log"
        self._logdir = f"{logdir}"
        self._fullLogPath = f"{self._logdir}/{self._logfile}"

        try:
            self._fileHandler = open(self._fullLogPath, "w")
        except PermissionError:
            print("Check the permissions of the logger or disable logging...")
        except OSError as e:
            print("FileSystem Error caught with message {e}", e)

        print(f"Logs for this session can be found in {self._fullLogPath}")

    def close(self):
        self._closeHandler()
        
    def _closeHandler(self):
        self._fileHandler.close()

    #prints a message to stdout and writes to a the timestamped log file
    def _log(self, message, level):
        toPrint = f"[{datetime.now()}][{level}]{message}\n"
        print(toPrint)
        try:
            self._fileHandler.write(toPrint)
        except OSError as e:
            print("FileSystem Error caught with message {e}", e)
            self._fileHandler.close()

    def writeWarn(self, message):
        self._log(message, "WARN")

    def writeError(self, message):
        self._log(message, "ERROR")
    
    def writeInfo(self, message):
        self._log(message, "INFO")

# Message Format
message = {
    "header": {
        "type": "",
        "sender": "",
        "recipient": "",
        "messNum": "",
        "time": "",
    },
    "encrypted_aes_key": "",
    "nonce": "",
    "ciphertext": "",
    "signature": "",
}
exitflag = 0
publicKey = ""
privateKey = ""
username = ""
password = ""
messNum = 0
msg_number_dict = {}
snd_number_dict = {}

def tampered_encrypt_and_sign(extra, sender_private_key, serv_sock):    
    sender_encrypt_and_sign(extra, sender_private_key, serv_sock)
    
def msg_number_verify(recipient, num):
    global msg_number_dict
    if msg_number_dict[recipient] == None:
        msg_number_dict[recipient] = num
        return True
    elif msg_number_dict[recipient] >= num:
        return False
    else:
        return True
        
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
def generate_keypair(name, password: bytes):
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


# ---------- receiver (User B) ----------
def receiver_decrypt_and_verify(package: dict[str, any], receiver_private_key, serv_sock):
    
    global message, msg_number_dict

    if package["header"]["type"] != "MESG":
        serv_sock.send(json.dumps({"header": {"type": "REPE"}}).encode())
        return 
    recipient = package["header"]["sender"]
    #do not receive if the message number does not match
    if msg_number_dict.get(recipient) == None:
       msg_number_dict[recipient] = 0
    elif int(package["header"]["messNum"]) == None or msg_number_dict[recipient] >= int(package["header"]["messNum"]):
        print("[X] An incoming message could not be read as the message nonce has already been sent by this user or is invalid.")
        return
    else:
        msg_number_dict[recipient] += 1

    messNum = snd_number_dict[recipient]
    
    message = {
        "header": {
            "type": "REQU",
            "sender": username,
            "recipient": recipient,
            "messNum": messNum,
            "time": datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        },
        "encrypted_aes_key": "N/A",
        "nonce": "N/A",
        "ciphertext": "N/A",
        "signature": "N/A",
    }
    toSend = json.dumps(message).encode()
    serv_sock.send(toSend)
    reply = serv_sock.recv(1024)
    sendPub = serialization.load_pem_public_key((json.loads(reply.decode()))["data"].encode())
    print(reply.decode())
    
    # 1. Recover AES key with receiver's private key
    try:
        aes_key = receiver_private_key.decrypt(base64.decodebytes(package["encrypted_aes_key"].encode()), OAEP)
    except ValueError:
        print("[X] Could not decrypt the AES key (wrong key or corrupted).")
        return None
    print(f"[1] AES key recovered with User B's private key: {b64(aes_key)}")

    # 2. Decrypt the message (GCM also checks it wasn't modified)
    try:
        data = AESGCM(aes_key).decrypt(base64.decodebytes(package["nonce"].encode()), base64.decodebytes(package["ciphertext"].encode()), None)
    except InvalidTag:
        print("[X] Decryption failed: ciphertext was tampered with.")
        return None
    message = package["header"]["sender"] + ": " + data.decode("utf-8")
    print(f"[2] Decrypted message: {message}")

    complete = (package["header"]["sender"], package["header"]["recipient"], str(package["header"]["messNum"]), 
    package["header"]["time"], package["encrypted_aes_key"], package["nonce"], package["ciphertext"])
    completeUse = ("/".join(complete))
    print(completeUse)

    #"/".join(complete).encode()

    # 3. Hash the decrypted message
    digest = hashlib.sha256(("/".join(complete)).encode()).digest()
    print(f"[3] SHA-256 hash of decrypted message: {digest.hex()}")

    # 4. Verify signature with sender's public key
    try:
        sendPub.verify(
            base64.decodebytes(package["signature"].encode()), digest, PSS, utils.Prehashed(hashes.SHA256())
        )
        print("[4] Signature VALID: message is from User A and unchanged.")
    except InvalidSignature:
        print("[X] Signature INVALID: not from User A, or message was altered.")
        return None

    return message


# ---------- sender message encryption function ----------
def sender_encrypt_and_sign(extra, sender_private_key, serv_sock):
    global message
    global snd_number_dict

    
    data = extra.split(" ", 1)
    recipient = data[0]
    plainText = data[1].encode("utf-8")

    if snd_number_dict.get(recipient) == None:
        snd_number_dict[recipient] = 0
    else:
        snd_number_dict[recipient] += 1

    messNum = snd_number_dict[recipient]
    
    message = {
        "header": {
            "type": "REQU",
            "sender": username,
            "recipient": recipient,
            "messNum": messNum,
            "time": datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        },
        "encrypted_aes_key": "N/A",
        "nonce": "N/A",
        "ciphertext": "N/A",
        "signature": "N/A",
    }
    toSend = json.dumps(message).encode()
    serv_sock.send(toSend)
    reply = serv_sock.recv(1024)
    if((json.loads(reply.decode()))["data"] == "No such user found."):
        print((json.loads(reply.decode()))["data"])
        return
    recepPub = serialization.load_pem_public_key((json.loads(reply.decode()))["data"].encode())

    # 1. AES key + encrypt message
    aes_key = AESGCM.generate_key(bit_length=256)
    nonce = os.urandom(12)
    ciphertext = AESGCM(aes_key).encrypt(nonce, plainText, None)
    print(f"[1] AES-256 key generated : {b64(aes_key)}")
    print(f"[2] Encrypted message     : {b64(ciphertext)}")

    # 2. Encrypt AES key with receiver's public key
    encrypted_aes_key = recepPub.encrypt(aes_key, OAEP)
    print(f"[3] AES key encrypted with User B's public key: {b64(encrypted_aes_key)}")

    time = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    complete = (username, recipient, str(messNum), time, base64.b64encode(encrypted_aes_key).decode(), 
    base64.b64encode(nonce).decode(), base64.b64encode(ciphertext).decode())
    completeUse = ("/".join(complete))
    print(completeUse)

    # 3. Hash the message
    digest = hashlib.sha256(("/".join(complete)).encode()).digest()
    print(f"[4] SHA-256 hash of message: {digest.hex()}")

    # 4. Sign the hash with sender's private key
    signature = sender_private_key.sign(
        digest, PSS, utils.Prehashed(hashes.SHA256())
    )
    print(f"[5] Signature (User A's private key): {b64(signature)}")

    # This bundle is what would be "sent" to User B
    message = {
        "header": {
            "type": "MESG",
            "sender": username,
            "recipient": recipient,
            "messNum": messNum,
            "time": time
        },
        "encrypted_aes_key": base64.b64encode(encrypted_aes_key).decode(),
        "nonce": base64.b64encode(nonce).decode(),
        "ciphertext": base64.b64encode(ciphertext).decode(),
        "signature": base64.b64encode(signature).decode(),
    }
    sendMessage("MESG", serv_sock)
    messNum = messNum+1


# ---------- listen function ----------
# Function that listens for incoming messages from the server and displays them
def listen(serv_sock):
    global exitflag
    # Checks for timeout
    try:
        # Prints data recieved 
        while True:
            if exitflag == 1:
                break
            data = serv_sock.recv(1024)
            if len(data) == 0 or data.decode() == None:
                continue
            message = receiver_decrypt_and_verify(json.loads(data.decode()),privateKey, serv_sock)
            print(message)
    # On timeout
    except OSError:
        # Informs the client they've timed out and returns
        print(f"Connection ended due to inactivity for 60 seconds \nGoodbye.")
        os.kill(os.getpid(), signal.SIGINT)
        return
        
        

# ---------- speak function ----------
def speak(serv_sock):
    global exitflag
    global messNum
    # Checks for timeout
    try:
        # Continuously scans for user input and sends it to the server
        while True:
            if exitflag == 1:
                break
            data = input()
            command = str(data)[:4].upper()
            plainText = str(data)[5:]
            if command.upper() == "MESG":
                sender_encrypt_and_sign(plainText, privateKey, serv_sock)
            elif command.upper() in ["TCIP", "TCRP", "TNUM", "TRDR", "TRSD"]:
                tampered_encrypt_and_sign(plainText, privateKey, serv_sock, command.upper())
            elif command.upper() == "LIST":
                sendMessage("LIST", serv_sock)
            elif command.upper() == "REPE":
                sender_encrypt_and_sign(plainText, privateKey, serv_sock)
            elif command.upper() == "QUIT":
                sendMessage("QUIT", serv_sock)
                exitflag = 1                    # signal to both threads upon the next loop to exit
            else:
                print(f"Unknown Command. Acceptable Commands: \nMESG [user] [message]\nLIST\nQUIT\n")
    # On timeout returns
    except OSError:
        return
    except KeyboardInterrupt:
        return


# ---------- send a message function ----------
def sendMessage(command, serv_sock):
    global message
    global exitflag

    
    if command == 'JOIN':
        message = {
            "header": {
                "type": "JOIN",
                "sender": username,
                "recipient": publicKey.public_bytes(
                    encoding=serialization.Encoding.PEM,
                    format=serialization.PublicFormat.SubjectPublicKeyInfo,
                    ).decode(),
                "messNum": messNum,
                "time": datetime.now().strftime('%Y-%m-%d %H:%M:%S')
            },
            "encrypted_aes_key": "N/A",
            "nonce": "N/A",
            "ciphertext": "N/A",
            "signature": "N/A",
        }
        toSend = json.dumps(message).encode()
        serv_sock.send(toSend)
        reply = serv_sock.recv(1024)
        print((json.loads(reply.decode()))["data"])
    elif command == 'MESG':
        toSend = json.dumps(message).encode()
        serv_sock.send(toSend)
    elif command == 'LIST':
        message = {
            "header": {
                "type": "LIST",
                "sender": username,
                "recipient": username,
                "messNum": messNum,
                "time": datetime.now().strftime('%Y-%m-%d %H:%M:%S')
            },
            "encrypted_aes_key": "N/A",
            "nonce": "N/A",
            "ciphertext": "N/A",
            "signature": "N/A",
        }
        toSend = json.dumps(message).encode()
        serv_sock.send(toSend)
        reply = serv_sock.recv(1024)                #receive the formatted string for the list of users
        print((json.loads(reply.decode()))["data"])
    elif command == 'QUIT':
        message = {
            "header": {
                "type": "QUIT",
                "sender": username,
                "recipient": username,
                "messNum": messNum,
                "time": datetime.now().strftime('%Y-%m-%d %H:%M:%S')
            },
            "encrypted_aes_key": "N/A",
            "nonce": "N/A",
            "ciphertext": "N/A",
            "signature": "N/A",
        }
        toSend = json.dumps(message).encode()
        serv_sock.send(toSend)                  #signals to server to close the socket and remove the entry

# ---------- main ----------
# Main function
def main():

    global username, password, publicKey, privateKey

    # Checks for correct number of arguments
    if len(sys.argv)!=2:	
        print("Usage: python client.py <server_port>")
        sys.exit(1)

    host = "127.0.0.1"
    # Define the port on which you want to connect
    port = int(sys.argv[1])
    
    while True:
        if not re.search(r"^[a-zA-Z0-9]{3,10}$", username):
            username = input("Please enter your username. (3-10 Characters)")
            continue
        if not re.search(r"^[a-zA-Z0-9]{5,16}$", password):
            password = input("Please enter your password. (5-16 Characters)")
            continue
        break
    print("Generating Key Pair...")
    privateKey, publicKey = generate_keypair(username, password.encode())
    
    # Creates the socket
    serv_sock = socket.socket(socket.AF_INET,socket.SOCK_STREAM)
    # Sets the timeout time
    serv_sock.settimeout(300)
    
    # connect to server on local computer
    serv_sock.connect((host,port))

    sendMessage("JOIN", serv_sock)
    
    # Creates 2 threads, one to listen for user input and send it to the server and one to listen for server messages and display them
    t1 = threading.Thread(target = listen, args=(serv_sock,))
    t2 = threading.Thread(target = speak, args=(serv_sock,))

    # Start both threads
    t1.start()
    t2.start()

    # Wait for the listening thread to finish
    t1.join()

if __name__ == "__main__":
    main()
