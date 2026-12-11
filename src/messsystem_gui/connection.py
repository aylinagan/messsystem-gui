from messsystem_gui.enums import Command
import serial
import time
from threading import Lock


class SerialConnection:
    """Class to create a serial connection"""
    def __init__(self):
        print("instance created")
        self.SerialObj = None
        self.mutex = Lock()

    def connect(self, port_no, baud_rate) -> bool:
        """
        Establishes the serial connection
        :return: bool: is connected successfully
        """
        try:
            self.SerialObj = serial.Serial(port_no)  # COMxx
        except serial.SerialException:
            return False
        self.SerialObj.baudrate = int(baud_rate)
        self.SerialObj.bytesize = 8  # Number of data bits = 8
        self.SerialObj.parity = 'N'  # No parity
        self.SerialObj.stopbits = 1  # Number of Stop bits = 1
        self.SerialObj.timeout = 10
        try:
            self.read().decode('ASCII')
            time.sleep(0.5)
            self.write(Command.echo.value + " 0")
            time.sleep(0.5)
            test = self.read().decode('ASCII')
            if not test.split('\r')[0] == "echo 0":
                return False
        except (serial.SerialException, UnicodeDecodeError):
            self.SerialObj.close()
            return False
        return True

    def read(self) -> str:
        """
        Reads the information sent by the device
        :return: str: device answer
        """
        with self.mutex:
            ans = self.SerialObj.readline()
        return ans

    def write(self, msg) -> None:
        """
        Writes commands to the device
        :return: None
        """
        msg = msg + '\r'
        msg = msg.encode()
        with self.mutex:
            self.SerialObj.write(msg)

    def disconnect(self) -> bool:
        """
        Closes the serial connection
        :return: bool: is the serial communication active
        """
        self.SerialObj.close()
        return self.SerialObj.isOpen()
