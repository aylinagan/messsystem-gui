from datetime import date
from collections import deque
from messsystem_gui.enums import Command
import random


class SimulatedConnection:

    def __init__(self):
        self.name = "Demo device"
        self.rcv_addr = "35A69F01C288"
        self.mac = "94B5557B5D54"
        self.dev_cfg = "0"
        self.date = date.today().strftime("%d/%m/%y")
        self.time = "12:30:00"
        self.alarm = "120"
        self.baudrate = "115200"
        self.port = "DEMOVERSION"
        self.buffer = deque()

    def connect(self, port_no, baud_rate)->bool:
        """
        Demo connection
        :return: bool: is connected successfully
        """
        if port_no == self.port and baud_rate == int(self.baudrate): 
            return True
        else: 
            return False
    
    def read(self) ->bytes:
        """
        Reads the information sent by the device
        :return: bytes: device answer
        """
        if not self.buffer:
            return b""
        else:
            text = self.buffer.popleft() + '\r\n'
            text = text.encode("utf-8")
        return text

       

    def write(self, msg) -> None:
        """
        Writes commands to the device
        :return: None
        """
        command, _ , parameter = msg.partition(" ")
        if command == Command.get_Name.value:
            self.buffer.append(self.name)
        elif command == Command.show_MAC.value:
            self.buffer.append(self.mac)
        elif command == Command.get_alarm.value:
            self.buffer.append(self.alarm)
        elif command == Command.get_date.value:
            self.buffer.append(self.date)
        elif command == Command.get_dev_cfg.value:
            self.buffer.append(self.dev_cfg)
        elif command == Command.get_rcv_addr.value:
            self.buffer.append(self.rcv_addr)
        elif command == Command.get_time.value:
            self.buffer.append(self.time)
        elif command == Command.get_R.value:
            zahl = random.uniform(50.20, 51.00)
            self.buffer.append(str(round(zahl, 2)))
        elif command == Command.get_temp.value:
            zahl = random.uniform(21.50, 22.50)
            self.buffer.append(str(round(zahl, 2)))
        elif command == Command.get_Vbat.value:
            zahl = random.uniform(3.85, 4.00)
            self.buffer.append(str(round(zahl, 2)))
        elif command == Command.get_VHV.value:
            zahl = random.uniform(249.0, 251.0)
            self.buffer.append(str(round(zahl, 2)))
        elif command == Command.set_Name.value:
            self.name = parameter
        elif command == Command.set_alarm.value:
            self.alarm = parameter
        elif command == Command.set_date.value:
            self.date = parameter
        elif command == Command.set_dev_cfg.value:
            self.dev_cfg = parameter
        elif command == Command.set_rcv_addr.value:
            self.rcv_addr = parameter
        elif command == Command.set_time.value:
            self.time = parameter
        elif command == Command.set_HV_state.value:
            pass
        elif command == Command.cal_ADC.value:
            pass
        elif command == Command.send_data.value:
            pass
        elif command == Command.echo.value:
            self.buffer.append(Command.echo.value + " 0")


    def disconnect(self) -> bool:
        return False