# Logan Jenkins
# CSC 154
# 11/28/2026
# Client-side code for a secure chat application

# import socket programming library
import sys
import socket
# import thread module
import threading
# import paths
from pathlib import Path
# import time
import time
import json

# A list of all the current clients
cliList = list()
cliListLock = threading.Lock()

# thread function
def threaded(cli_sock):

    # Check for timeout 
    try:
        # Continuously wait for imput
        while True:    
            # data received from client
            data = cli_sock.recv(1024)
            if len(data) == 0:
                doquit(None, cli_sock)
                break
            message = json.loads(data.decode())
            print(message)
            if message["header"]["type"] == "JOIN":
                join(message, cli_sock)
            elif message["header"]["type"] == "REQU":
                requ(message, cli_sock)
            elif message["header"]["type"] == "MESG":
                mesg(message, cli_sock)
            elif message["header"]["type"] == "LIST":
                dolist(message, cli_sock)
            elif message["header"]["type"] == "QUIT":
                doquit(message, cli_sock)
                break
            else:
                print("ERROR: Unrecognized Message")

    # In case of a timeout
    except OSError:
        #Close the socket
        doquit(None, cli_sock)

# ------------------ join function --------------------
def join(message, cli_sock):
    # Access global client list
    global cliList

    # If the client list hasn't yet reached 10, continue
    if len(cliList) != 10:
        print("Made it to join!")
        cliListLock.acquire()
        cliList.append(tuple((message["header"]["sender"], message["header"]["recipient"],cli_sock)))
        cliListLock.release()
        print("Appended")
        print(cliList)
        #MAKE THIS PART A LIST
        #data = "You've joined!"
        #cli_sock.send(data.encode())
    else:
        data = {"message": "The server is full"}
        cli_sock.send(data.encode())
        return 

# ------------------- requ function ---------------------
def requ(message, cli_sock):
    global cliList
    print("Made it to requ!")
    print(message["header"]["recipient"])
    for x in cliList:
        print(x[0])
        if x[0] == message["header"]["recipient"]:
            cli_sock.send(x[1].encode())
            return

    #cli_sock.send("No such user found".encode())
    return

# -------------------- mesg function --------------------
def mesg(message, cli_sock):
    global cliList

    for x in cliList:
        if x[0] == message["header"]["recipient"]:
            x[2].send(json.dumps(message).encode())
            return 

def dolist(_, cli_sock): # send a formatted list of currently connected users
    global cliList
    x = "\n".join([name for name, _, _ in cliList])
    cli_sock.send(f"SERVER: ONLINE USERS\n-----------------\n{x}".encode())
    return

def doquit(message, cli_sock): # send a list of currently connected users
    global cliList
    user = None
    if message != None: #user quit
        cli_sock.close()
        cliListLock.acquire()
        cliList = [x for x in cliList if x[0] != message["header"]["sender"] and x[2] is not cli_sock]
        cliListLock.release()
        print(f"{message["header"]["sender"]} has disconnected...")
    else: #user was timed out
        user, recp, sock = [x for x in cliList if x[2] is cli_sock][0]
        cliListLock.acquire()
        cliList = [x for x in cliList if x[2] is not cli_sock]
        cliListLock.release()
        print(f"{user} has disconnected...")
        
    return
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