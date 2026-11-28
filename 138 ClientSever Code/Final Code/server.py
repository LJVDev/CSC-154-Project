# Logan Jenkins
# CSC 138 Section 1
# 11/25/2025
# Server-side code for a basic chat application

import os
import base64
import hashlib

from cryptography.hazmat.primitives.asymmetric import rsa, padding, utils
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.exceptions import InvalidSignature, InvalidTag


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


# ---------- sender (User A) ----------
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


# import socket programming library
import sys
import socket
# import thread module
import threading
# import paths
from pathlib import Path
# import time
import time

# A list of all the current clients
cliList = list()

# thread function
def threaded(cli_sock):
    
    # Stores the username--used for validation
    user = ""
    # Access global client list
    global cliList

    # Check for timeout 
    try:
        # Continuously wait for imput
        while True:    
            # data received from client
            data = cli_sock.recv(1024)
            # Splits data into the command section and the extras section
            command = str(data.decode())[:4].upper()
            extra = str(data.decode())[5:]

            # Based on command name, runs a particular function
            if command == "JOIN":
                # Join function returns user, which is used to validate someone has joined the chatroom for other functions
                user = join(cli_sock,extra)
                if user == -1:
                    cli_sock.close()
                    break
            elif command == "LIST":
                list(cli_sock,user)
            elif command == "QUIT":
                # On quit, after function, close the socket and leave the while loop
                QUIT(cli_sock,user)
                cli_sock.close()
                break
            elif command == "MESG":
                mesg(cli_sock, user, extra)
            elif command == "BCST":
                bcst(cli_sock, user, extra)
            elif command == "LOG":
                log(cli_sock, user)
            # Error message for if a command is unrecognized
            else:
                print(f"Command {command} not recognized.")
                data = f"Command {command} not recognized."
                cli_sock.send(data.encode())
    # In case of a timeout
    except OSError:
        # Logs the inactivity termination
        print(f"{user}'s session is terminated due to inactivity for 60 seconds.")
        # Informs other users the inactive user has left the chat
        data = f"{user} left"      
        for x in cliList:
            # If the terminated user's spot in the list is reached, remove them
            if user == x[0]:
                cliList.remove(x)
            # Otherwise, send data
            else:
                x[1].send(data.encode())
        #Close the socket
        cli_sock.close()

# Function for joining the chatroom
def join(cli_sock, extra):
    
    # Access global client list
    global cliList

    userdata = extra.split(r' ')

    if len(userdata) != 3:
        cli_sock.send("Invalid Arguments Sent. Closing Connection...")
        return -1
    
    user = userdata[0]
    
    # If the client list hasn't yet reached 10, continue
    if len(cliList) != 10:
        # Checks the user hasn't already joined
        for x in cliList:
            # If they have, tells them they've joined already and returns
            if x[0] == extra:
                data = "You've already joined!"
                cli_sock.send(data.encode())
                return
        # If they haven't, adds them to the client list
        # cliList.append(tuple((extra,cli_sock)))
        print(f"{extra} joined the chatroom!")
        # Informs everyone the new user has joined the chatroom
        data = f"{extra} joined!"
        for x in cliList:
            x[1].send(data.encode())
        # Return their username to be saved--will be used for validation
        return extra
    #Otherwise, return
    else:
        data = "Chat room is full!"
        cli_sock.send(data.encode())
        return 

# Function for displaying the list of chatters
def list(cli_sock, user):

    # Access global client list
    global cliList
    data = ""

    # Checks the user is in the client list
    if (user,cli_sock) in cliList:
        # Grabs the username of everyone in the client list
        for x in cliList:
            data += f"{x[0]}\n"
        # Removes the last \n
        data = data[:-1]
        # Sends list to the user
        cli_sock.send(data.encode())
    # If not, tells them they need to join the chatroom first
    else:
        data = "Please join first!"
        cli_sock.send(data.encode())
        
# Function for a user to disconnect from the server
def QUIT(cli_sock, user):
    
    # Access global client list
    global cliList

    # Checks the user is in the client list
    if (user,cli_sock) in cliList:
        # Sends the data QUIT to the client. Client code uses this to break its loops and close connection
        data = "QUIT"
        cli_sock.send(data.encode())

        # Goes through the client list and removes the user
        for x in cliList:
            if str(x[0]) == str(user):
                cliList.remove(x)  
        # Sends to the user's terminal that they're quitting the chat room
        data = f"{user} is quitting the chat room!" 
        cli_sock.send(data.encode())
        # Tells everyone in the chat room that user has left
        data = f"{user} left"      
        for x in cliList:
            x[1].send(data.encode())
    # If not, tells them they need to join the chatroom first
    else:
        data = "Please join first!"
        cli_sock.send(data.encode())

# Functon for a user to send a message to another user 
def mesg(cli_sock, user, extra):

    # Access global client list
    global cliList

    # Checks the user is in the client list
    if (user,cli_sock) in cliList:
        # Checks that the message has the proper formating
        if " " not in extra:
            # If not, tells the proper usage format and returns
            data = "Usage: mesg <user> <message>"
            cli_sock.send(data.encode())
            return
        
        #Splits the non-command portion into two parts: name of the user and message
        n = extra.split(" ", 1)
        # Message for the user
        data = f"{user}: {n[1]}"

        # Searches through the list for the proper user
        for x in cliList:
            if n[0] == x[0]:
                # When found, send them the message and return
                x[1].send(data.encode())
                # Adds the exchange to the logs 
                logMesg(data, user, x[0])
                return
        # If the user isn't found, informs the sender
        data = "User not found"
        cli_sock.send(data.encode())
    # If not, tells them they need to join the chatroom first
    else:
        data = "Please join first!"
        cli_sock.send(data.encode())

# Function to broadcast a message to all users
def bcst(cli_sock, user, extra):

    # Access global client list
    global cliList
    
    # Checks the user is in the client list
    if (user,cli_sock) in cliList:
        
        # Sends to the user's terminal that they're sending a broadcast
        data = f"{user} is sending a broadcast!"
        cli_sock.send(data.encode())
        
        # Formats the data they want to send
        data = f"{user}: {extra}"

        # Sends the data to all users
        for x in cliList:
            x[1].send(data.encode())
            # Adds the exchange to the logs
            logMesg(data, user, x[0])
    # If not, tells them they need to join the chatroom first
    else:
        data = "Please join first!"
        cli_sock.send(data.encode())

# Function to create a .chat file path for a given username
def chat_path(name):
    return Path(f"{name}.chat")

# Function that returns a log of all messages the user has sent and recieved
def log(cli_sock, user):

    data = ""

    # Checks the user is in the client list
    if (user,cli_sock) in cliList:
        # Build path to target chat file
        path = chat_path(user)                  
        # Open file in read mode
        with path.open("r") as f:                 
            lines = f.readlines()
        
        # Adds each line to data, putting an extra newline between them
        for ln in lines:                         
            data += f"{ln}\n"
        # Sends the data to the user
        cli_sock.send(data.encode())
    # If not, tells them they need to join the chatroom first
    else:
        data = "Please join first!"
        cli_sock.send(data.encode()) 

# Function that logs message exchanges between users
def logMesg(msg, user, target):

    # Access global client list
    global cliList

    # Saves the time
    ts = time.strftime("%Y-%m-%d %H:%M:%S")

    # Writes to logs in pairs, first updating the sender's log and then updating the target's log
    # Open file in append mode
    with chat_path(user).open("a") as f:  
        # Write formatted message   
        f.write(f'[{ts}] INFO: Message sent by {user} to {target} -- "{msg}"\n')   
    with chat_path(target).open("a") as f:
        f.write(f'[{ts}] INFO: Message sent from {user} to {target} -- "{msg}"\n')   
    
# Main function
def main():
    # Checks for the correct number of arguments
    if len(sys.argv)!=2:
        print("Usage: python server.py <port number>")
        sys.exit(1)
    # Set the port number
    port = int(sys.argv[1])
    # creates the TCP socket
    serv_sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    # Binds the socket
    serv_sock.bind(("127.0.0.1", port))

    print("The Chat Server Started")

    # put the socket into listening mode
    serv_sock.listen(10)

    # a forever loop until client wants to exit
    while True:
        # establish connection with client
        cli_sock, addr = serv_sock.accept()
        # Sets timeout
        cli_sock.settimeout(60)
        # lock acquired by client
        # print_lock.acquire()
        print('Connected to :', addr[0], ':', addr[1])
        # Start a new thread and return its identifier
        t1 = threading.Thread(target = threaded, args=(cli_sock,))
        # receive_thread = threading.Thread(target=receive,args=(nickname, client_socket,))
        t1.start()

if __name__ == "__main__":
    main()