from PyQt5.QtCore import QThread, pyqtSignal
from messsystem_gui.enums import Command, Variables
import time
import csv
import subprocess
import re
import sys
import serial


class ReadConnectionInfoThread(QThread):
    """ Thread class to collect the device connection information """
    info_dict = pyqtSignal(dict)

    def __init__(self, connection, parent = None):
        super(ReadConnectionInfoThread, self).__init__(parent)
        self.connection = connection

    def run(self) -> dict:
        """
        Initialization of functions and variables
        :return: dict: collected information
        """
        infos = {Command.show_MAC.value: "",
                 Command.get_rcv_addr.value: "",
                 Command.get_Name.value: "",
                 Command.get_dev_cfg.value: "",
                 Command.get_date.value: "",
                 Command.get_alarm.value: "",
                 Command.get_time.value: ""}
        for key in infos.keys():
            self.connection.write(key)
            response = self.connection.read()
            infos[key] = response.decode("utf-8").split("\r\n")[0]

        self.info_dict.emit(infos)


class WriteSettingsInfoThread(QThread):
    """ Thread class to write change settings into the device"""
    is_sent = pyqtSignal(bool)

    def __init__(self, connection, infos, parent = None):
        super(WriteSettingsInfoThread, self).__init__(parent)
        self.connection = connection
        self.infos = infos

    def run(self) -> bool:
        """
        Writes change settings into the device
        :return: bool: is the information sent
        """
        try:
            for key, value in self.infos.items():
                self.connection.write(key + " " + value)
            # read to flush buffer
            self.connection.read()
            self.is_sent.emit(True)
        except serial.SerialException:
            self.is_sent.emit(False)


class MeasurementThread(QThread):
    """ Thread class to fetch the measurement data from the device"""
    info_dict = pyqtSignal(dict)

    def __init__(self, connection, parent = None):
        super(MeasurementThread, self).__init__(parent)
        self.connection = connection
        self.is_stopped = True
        self.fieldnames = [Variables.time.value, Variables.VHV.value, Variables.Vbat.value,
                           Variables.temp.value, Variables.R.value]

    def run(self) -> dict:
        """
        Reads measurement data cyclically and stores these in a csv data
        :return: dict: measurement data
        """
        infos = {Command.get_VHV.value: "",
                 Command.get_Vbat.value: "",
                 Command.get_temp.value: "",
                 Command.get_R.value: ""}
        self.is_stopped = False

        # create csv data
        with open("data.csv", "w") as csv_file:
            csv_writer = csv.DictWriter(csv_file, fieldnames=self.fieldnames)
            csv_writer.writeheader()
        start_time = time.time()

        while not self.is_stopped:
            self.connection.write(Command.set_HV_state.value + " 1")
            for key in infos.keys():
                self.connection.write(key)
                response = self.connection.read()
                infos[key] = response.decode("utf-8").split("\r\n")[0]

            self.info_dict.emit(infos)
            current_time = time.time()

            # write into csv data
            with open("data.csv","a") as csv_file:
                csv_writer = csv.DictWriter(csv_file, fieldnames=self.fieldnames)
                values = {
                    Variables.time.value: int(current_time - start_time),
                    Variables.VHV.value: infos[Command.get_VHV.value],
                    Variables.Vbat.value: infos[Command.get_Vbat.value],
                    Variables.temp.value: infos[Command.get_temp.value],
                    Variables.R.value: infos[Command.get_R.value]
                }
                csv_writer.writerow(values)

            self.connection.write(Command.set_HV_state.value + " 0")
            time.sleep(2)

    def stop(self) -> None:
        """
        Stops the measurement
        :return: None
        """
        self.is_stopped = True


class PrgBarThread(QThread):
    """ Thread class to create a Progressbar for adc calibration"""
    prg_status = pyqtSignal(int)

    def __init__(self, parent = None):
        super(PrgBarThread, self).__init__(parent)

    def run(self) -> int:
        """
        Starts progress
        :return: int: progress status
        """
        for i in range(201):
            time.sleep(0.1)
            self.prg_status.emit(i)


class FlashThread(QThread):
    """ Thread class to flash the device firmware"""
    is_done = pyqtSignal(bool)
    prog_state = pyqtSignal(int)
    prog_state_txt = pyqtSignal(str)

    def __init__(self,fname1, port, parent=None):
        super(FlashThread, self).__init__(parent)
        self.fname1 = fname1
        self.port = port

    def run(self) -> [str,int]:
        """
        Starts the flashing process
        :return: [str,int]: progress output and percentage
        """
        command = [
            sys.executable,
            '-m', 'esptool',
            '--port', self.port,
            '-b', '921600',
            'write_flash',
            '0x00000',
            self.fname1
        ]

        # Run the command and capture stdout and stderr in real-time
        process = subprocess.Popen(command, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)

        # Get the output line by line
        for line in process.stdout:
            percentage_pattern = re.compile(r'Writing at 0x\w+... \((\d+) %\)')
            percentages = percentage_pattern.findall(line)
            print(line, end='')
            self.prog_state_txt.emit(line.strip('\n'))
            if len(percentages) != 0:
                self.prog_state.emit(int(percentages[0]))

        # Wait for the process to finish
        process.wait()

        # Check for errors
        if process.returncode == 0:
            print("Uploaded successfully.")
            print(process.stdout)
            self.is_done.emit(True)
        else:
            print("Error during upload!!!")
            print(process.stderr)
            self.is_done.emit(False)

