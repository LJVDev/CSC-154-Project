#!/bin/python3

#From the instructions:
#   First, it acts as a directory: when a client joins, it registers a username
#   together with its RSA public key, and any other client can ask the server for that public key
from datetime import datetime
import re

class Handled:
    _taskGroup

#this object is our debug logging
#calling an instantiated logger x with x.info()
class Logger():
    #creates log file <logfile>, within <logdir>
    def __init__(self, logdir="./logs"):
        self._logfile = f"{(datetime.now()).strftime('%m-%d-%H-%M')}.log"
        self._logdir = f"{logdir}"
        self._fullLogPath = f"{self.logdir}/{self.logfile}"

        try:
            self._fileHandler = open(self._fullLogPath, "w")
        except PermissionError:
            print("Check the permissions of the logger or disable logging...")
        except OSError as e:
            print("FileSystem Error caught with message {e}", e)

        print("Logs for this session can be found in {self._fullLogPath}")
    
    def _closeHandler(self):
        self._fileHandler.close()

    #prints a message to stdout and writes to a the timestamped log file
    def _log(self, message, level)
        toPrint = f"[{datetime.now()}][{level}]{message}\n"
        print(toPrint)
        try:
            self._fileHandler.write(toPrint)
        except OSError as e:
            print("FileSystem Error caught with message {e}", e)
            close(self._fileHandler)

    def writeWarn(message):
        _log(message, "WARN")

    def writeError(message):
        _log(message, "ERROR")
    
    def writeInfo(message):
        _log(message, "INFO")

class UserRegistry:
    registryList = None
    def __init__(self, registryList=dict()):
        self.registryList = registryList

class Client:
    def __init__(self, user=None, key=None):
        self.user = user
        self.key = key

    @property
    def user(self):
        return self.user

    @user.setter
    def user(self, user, registry):
        if user in registry:
            print("Already in registry")
            self.user = None
            return
        self.user = user
    
    @property
    def key(self):
        return self.key

    @key.setter
    def key(self, key):
        self.key = key

test = Logger()
test.closeHandler()
