# Logan Jenkins
# CSC 154
# 11/28/2026
# Client-side code for a secure chat application

# import socket programming library
from io import TextIOWrapper
from operator import concat
import sys
import socket
# import thread module
import threading
# import paths
from pathlib import Path
# import time
import time
import json
import random
from datetime import datetime

# A list of all the current clients
cliList = list()
cliListLock = threading.Lock()
repeat = ""

class Logger:
    #creates log file <logfile>, within <logdir>
    def __init__(self, logdir="./logs"):
        Path("./logs/").mkdir(exist_ok=True)
        self._logfile = f"{(datetime.now()).strftime('%m-%d-%H-%M')}.log"
        self._logdir = f"{logdir}"
        self._fullLogPath = f"{self._logdir}/{self._logfile}"
        self.fileHandler = open(self._fullLogPath, "x")


    def close(self):
        self._closeHandler()
        
    def _closeHandler(self):
        self.fileHandler.close()

    #prints a message to stdout and writes to a the timestamped log file
    def _log(self, message, level):
        toPrint = f"[{datetime.now()}][{level}]{message}\n"
        print(toPrint)
        try:
            self.fileHandler.write(toPrint)
        except OSError as e:
            print("FileSystem Error caught with message {e}", e)
            self.fileHandler.close()

    def writeWarn(self, message):
        self._log(message, "WARN")

    def writeError(self, message):
        self._log(message, "ERROR")
    
    def writeInfo(self, message):
        self._log(message, "INFO")
        
msgNumLock = threading.Lock()
mal_mode_flag = 0
current_msg_num = 0
tmp_msg = ""
logger = Logger()


# thread function
def threaded(cli_sock):
    # Check for timeout 
    try:
        global mal_mode_flag, tmp_msg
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
            elif message["header"]["type"] == "REPE":
                repe(message, cli_sock)
            elif message["header"]["type"] == "QUIT":
                doquit(message, cli_sock)
                break
            else:
                print("ERROR: Unrecognized Message")

    # In case of a timeout
    except OSError:
        #Close the socket
        doquit(None, cli_sock)
    
def tamper(message):
    global cliList
    #flip 12th bit for cipher
    copy = message.copy()
    
    if copy["header"]["type"] == "TCIP": #Tamper CIPher
        copy["header"]["type"] = "MESG"
        copy["ciphertext"][5] = message["ciphertext"][5] ^ 0b11111111
    if copy["header"]["type"] == "TRCP": #Tamper ReCiPient
        copy["header"]["type"] = "MESG"
        copy["header"]["recipient"] = [x for x,y,z in cliList if x != copy["header"]["recipient"] and x != copy["header"]["sender"]][random.randint(0,len(cliList))]
    if copy["header"]["type"] == "TNUM": #Tamper message NUMber
        copy["header"]["type"] = "MESG"
        copy["header"]["msgNum"] -= 1
    if copy["header"]["type"] == "TRDR": #Tamper ReDiRect message
        copy = tmp_msg
    if copy["header"]["type"] == "TRSD": #Tamper ReSenD prior message
        copy = tmp_msg
        
        

# ------------------ join function --------------------
def join(message, cli_sock):
    # Access global client list
    global cliList

    # If the client list hasn't yet reached 10, continue
    if len(cliList) != 10:
        cliListLock.acquire()
        cliList.append(tuple((message["header"]["sender"], message["header"]["recipient"],cli_sock)))
        cliListLock.release()
        dolist(message, cli_sock)
    else:
        data = {"message": "The server is full"}
        cli_sock.send(data.encode())
        return 

# ------------------- requ function ---------------------
def requ(message, cli_sock):
    global cliList
    global repeat

    for x in cliList:
        if x[0] == message["header"]["recipient"]:
            repeat = {"header": {"type": "REQU"}, "data": x[1]}
            cli_sock.send(json.dumps(repeat).encode())
            return

    repeat = {"header": {"type": "REQU"}, "data": "No such user found."}
    cli_sock.send(json.dumps(repeat).encode())
    return

# -------------------- mesg function --------------------
def mesg(message, cli_sock):
    
    global cliList, mal_mode_flag, logger
    
    if mal_mode_flag == 1: #tamper cipher
        if message["ciphertext"][5].lower() == 'a':
           message["ciphertext"] = concat(message["ciphertext"][:-1],'b')
        else:
           message["ciphertext"] = concat(message["ciphertext"][:-1],'a')
        logger.writeInfo("Ciphered Text was Tampered...")
    elif mal_mode_flag == 2: #tamper sequence number
        message["header"]["messNum"] = '-1'
        logger.writeInfo("Sequence Number was Tampered...")
    
    for x in cliList:
        if x[0] == message["header"]["recipient"]:
            x[2].send(json.dumps(message).encode())
            logger.writeInfo(f"MSG [{message["header"]["sender"]}->{message["header"]["recipient"]}] - {message}")
            return 

# ----------------------- repe function ------------------
def repe(message, cli_sock):
    global repeat
    cli_sock.send(json.dumps(repeat).encode()) 

def dolist(_, cli_sock): # send a formatted list of currently connected users
    global cliList
    global repeat
    x = "\n".join([name for name, _, _ in cliList])
    repeat = {
        "header": {
            "type": "LIST",
        },
        "data": f"SERVER: ONLINE USERS\n-----------------\n{x}",
    }

    cli_sock.send(json.dumps(repeat).encode())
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
    global mal_mode_flag, logger
    # Checks for the correct number of arguments
    try:
        if not (len(sys.argv) == 2 or len(sys.argv) == 3):
            print("Usage: python server.py <port number> [-m<1|2|3|4>] ")
            sys.exit(1)
        elif len(sys.argv) == 3:
            mal_mode_flag = int(sys.argv[2])
        else:
            pass
            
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
            cli_sock.settimeout(300)
            # lock acquired by client
            # print_lock.acquire()
            print('Connected to :', addr[0], ':', addr[1])
            # Start a new thread and return its identifier
            t1 = threading.Thread(target = threaded, args=(cli_sock,))
            # receive_thread = threading.Thread(target=receive,args=(nickname, client_socket,))
            t1.start()
    except KeyboardInterrupt:
        logger.close()
        sys.exit(0)

    

if __name__ == "__main__":
    main()