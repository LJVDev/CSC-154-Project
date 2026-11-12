# Logan Jenkins
# CSC 138 Section 1
# 11/25/2025
# Client-side code for a basic chat application


# import socket programming library
import sys
import socket
# import thread module
import threading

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

 
if __name__ == '__main__':
  main()
