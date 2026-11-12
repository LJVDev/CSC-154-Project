# Program to illustrate threading from client machine in a chat-server application

# Import socket module
import sys
import socket
def main():
      if len(sys.argv)!=3:	
            print("Usage: python client.py <server_ip> <server_port>")
            sys.exit(1)
      host = sys.argv[1]
      # Define the port on which you want to connect
      port = int(sys.argv[2])
      serv_sock = socket.socket(socket.AF_INET,socket.SOCK_STREAM)
 
      # connect to server on local computer
      serv_sock.connect((host,port))
 
       # message you send to server
       #print("This is string reversal program")
       #message = input("Enter yuor string:")
      while True:
            print("This is string reversal program")
            message = input("Enter the desired string:")

            # message sent to server
            serv_sock.send(message.encode('ascii')) 
            # message received from server
            data = serv_sock.recv(1024)
            # print the received message
            # here it would be a reverse of sent message
            print('Received from the server :',str(data.decode('ascii')))
      
            # ask the client whether he wants to continue
            resp = input('\nDo you want to continue(y/n) :')
            if resp == 'y':
                  continue
            else:
                  break

      # close the connection
      serv_sock.close()
 
if __name__ == '__main__':
  main()
