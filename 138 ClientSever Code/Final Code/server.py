# Logan Jenkins
# CSC 138 Section 1
# 11/25/2025
# Server-side code for a basic chat application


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
        cliList.append(tuple((extra,cli_sock)))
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
    serv_sock.bind(("0.0.0.0", port))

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