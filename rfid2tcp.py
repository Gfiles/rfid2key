#pyinstaller.exe --clean --onefile --add-data "devcon.exe;." rfid2key.py
import time
import socket
import subprocess
import math
import json
import os
import sys
import time
import serial #pip install pyserial
import serial.tools.list_ports
from pynput.keyboard import Key, Controller

keyboard = Controller()
VERSION = "2050.10.06"
print(f"Version: {VERSION}")

def on_exit(signal_type):
   print('caught signal:', str(signal_type))
   
def readConfig(settingsFile): 
   if os.path.isfile(settingsFile):
      with open(settingsFile) as json_file:
         data = json.load(json_file)
   else:
      data = {
            "doc": "Configuration File Description",
            "doc_debug": "True: prints nfcID to console",
            "debug": False,
            "uart": "auto",
            "baudrate": 9600,
            "usbName": "USB",
            "serialOn": True,
            "numComs": 12,
            "tcpServerIP": "0.0.0.0",
            "tcpPort": 24242,
            "useTcp": True,
            "useKeyPress": False,
            "keyPress" : "abcdefghijklmnopqrstuvwxyz",
            "doc_sendMsg": "always, onChange, timer",
            "sendMsg": "onChange",
            "sendEvery" : 1,
            "arduinoDriver" : "USB\\VID_1A86&PID_7523",
            "output" : [
               [
                  "4d66995be2a81",
                  "46d6d95be2a81",
                  "46c6d95be2a81",
                  "4387295be2a81"
               ],
               [
                  "42e7695be2a81",
                  "48a6695be2a81",
                  "1d7f7d6331080",
                  "4527a95be2a81"
               ],
               [
                  "1d967d6331080",
                  "1d987d6331080",
                  "1d947d6331080",
                  "1d957d6331080"
               ],
               [
                  "335568f7"
               ]
            ]
        }

      # Serializing json
      json_object = json.dumps(data, indent=4)
 
      # Writing to config.json
      with open(settingsFile, "w") as outfile:
         outfile.write(json_object)
   return data

def main():
   global lastMessage
   global lastTime
   if serialOn:
      nfcID = ser.readline().strip().decode()
      hasKey = False
      if len(nfcID) > 0:
         if debug:
            print(nfcID)
         else:
            for key in range(len(output)):
               try:
                  foundID = output[key].index(nfcID)
                  if debug:
                     print(f"foundID = {foundID}")
                  hasKey = True
                  break
               except ValueError:
                  if debug:
                     print(f"No Tags")
                     pass
      if hasKey:            
         if sendMsg == "onChange":
            if lastMessage != nfcID:
               lastMessage = nfcID
               return keyPress[key]
         else:
            lastMessage = ""
         if sendMsg == "always":
            return keyPress[key]
         if sendMsg == "timer":
            if (time.time() - lastTime) > sendEvery:
               lastTime = time.time()
               return keyPress[key]
      else:
         lastMessage = ""
   return 0
    
#import win32api # pip install pypiwin32
#win32api.SetConsoleCtrlHandler(on_exit, True)

# Get the current working
# directory (CWD)
try:
    this_file = __file__
except NameError:
    this_file = sys.argv[0]
this_file = os.path.abspath(this_file)
if getattr(sys, 'frozen', False):
    cwd = os.path.dirname(sys.executable)
    bundle_dir = sys._MEIPASS
else:
    cwd = os.path.dirname(this_file)
    bundle_dir = os.path.dirname(os.path.abspath(__file__))

print("Current working directory:", cwd)

# Read Config File
settingsFile = os.path.join(cwd, "config.json")
config = readConfig(settingsFile)
debug = config["debug"]
baudrate = config["baudrate"]
uart = config["uart"]
usbName = config["usbName"]
serialOn = config["serialOn"]
numComs = config["numComs"]
tcpServerIP = config["tcpServerIP"]
tcpPort = config["tcpPort"]
useTcp = config["useTcp"]
useKeyPress = config["useKeyPress"]
keyPress = config["keyPress"]
output = config["output"]
sendMsg = config["sendMsg"]
arduinoDriver = config["arduinoDriver"]
sendEvery = config["sendEvery"]
    
# setup Seiral
noSerial = True
while noSerial:
    try:
        if uart == "auto":
            ports = list(serial.tools.list_ports.comports())
            for p in ports:
                if usbName in p.description:
                    uart = p.device
        print(f"Using port: {uart}")
        
        ser = serial.Serial(
            port=uart,
            baudrate=baudrate,
            timeout=1
        )
        noSerial = False
        uartOn = True
        ser.flush()
    except serial.SerialException as e:
        #print("An exception occurred:", e)
        if "PermissionError" in str(e):
            print("PermissionError")
            print("Restart arduino driver")
            print(f"Using driver: {arduinoDriver}")
            devconFile = os.path.join(bundle_dir, "devcon.exe")
            subprocess.run([devconFile, "disable", arduinoDriver])
            subprocess.run([devconFile, "enable", arduinoDriver])
        else:
            print("An unexpected serial error occurred.")
    except Exception as error:
        print("An unexpected error occurred:", error)
lastMessage = ""
lastTime = 0
while useTcp:
   try:
      with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
         s.bind((tcpServerIP, tcpPort))
         s.listen()
         print("TCP Server Ready")
         conn, addr = s.accept()
         with conn:
            print('Connected by', addr)
            serverReady = True
            while serverReady:
               msg = main()
               if output != 0:
                  print(msg)
                  conn.sendall(bytes(msg, "utf-8"))
                  if useKeyPress:
                     keyboard.press(msg)
                     keyboard.release(msg)
   except Exception as e:
      print(e)
      s.close()
      print("Server Closed")
      serverReady = False
      ser.close()
      print("Restarting TCP Server in 2 seconds")
      time.sleep(2)

while useKeyPress:
   try:
      msg = main()
      if msg != 0:
         keyboard.press(msg)
         keyboard.release(msg)
         print(msg)
        
   except KeyboardInterrupt:
      ser.close()
