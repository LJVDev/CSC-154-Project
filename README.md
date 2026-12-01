# CSC-154-Project

Execution Instructions:

* Requires: pip install cryptography
* NOTE: All communication is done over localhost (127.0.0.1)

Server Safe Mode:
1. Run "python server.py <port_number>" in a terminal

2. Run "python client.py <port number>" in a seperate terminal on the same machine
    * If more clients are desired, continue to run "python client.py <port number>" in seperate terminals
    * The port numbers you use for the server and each client need to be the same


Server Malicious Mode:
1. Run "python server.py <port_number> <1 or 2>" in a terminal
    * If you run the server in malicious mode 1, the server will swap part of the cipher text for an incoming message before forwarding it
    * If you run the server in malicious mode 2, the server will change the message number for an incoming message to simulate an attack

2. Run "python client.py <port number>" in a seperate terminal on the same machine
    * If more clients are desired, continue to run "python client.py <port number>" in seperate terminals
    * The port numbers you use for the server and each client need to be the same


Client Functionality:
* When joining, you will be prompted for a username and password. Afterwards, you can run one of three commands
    * MESG - By putting "MESG [username] [message] you can send a message to the given username. If they don't exist, the server 
    will tell you so
    * LIST - By putting "LIST" the server will return you a list of every user currently in the server
    * QUIT - By putting "QUIT" the server will disconnect you and the program will end.


Logging Functionality:
* The server will update the logs at the end of its session. To achieve this, make sure to use a keyboard interrupt (ctrl+c) when you're done with the server.
    * If you just delete the process outright, it won't save the logs!