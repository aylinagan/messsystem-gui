from PyQt5.QtWidgets import QApplication, QMainWindow, QMessageBox, QFileDialog, QWidget, QVBoxLayout, QProgressBar, QListWidget
from PyQt5.QtSerialPort import QSerialPortInfo
from PyQt5.QtCore import QDateTime
from PyQt5 import QtCore
from PyQt5 import QtWidgets
from Enums import Severity, Command, Variables
from gui import Ui_MainWindow
from threads import ReadConnectionInfoThread, WriteSettingsInfoThread, MeasurementThread, PrgBarThread, FlashThread
from connection import SerialConnection
from matplotlib.animation import FuncAnimation
from matplotlib.backends.backend_qt5agg import FigureCanvasQTAgg as FigureCanvas
from dotenv import find_dotenv, load_dotenv
import matplotlib.pyplot as plt
import pandas as pd
import json
import os
import string
import sys

dotenv_path = find_dotenv()
load_dotenv(dotenv_path)

class MainWindowExec:
    """Main window class"""
    def __init__(self):

        # Handle high resolution displays:
        if hasattr(QtCore.Qt, 'AA_EnableHighDpiScaling'):
            QtWidgets.QApplication.setAttribute(QtCore.Qt.AA_EnableHighDpiScaling, True)
        if hasattr(QtCore.Qt, 'AA_UseHighDpiPixMaps'):
            QtWidgets.QApplication.setAttribute(QtCore.Qt.AA_UseHighDpiPixMaps, True)

        app = QApplication(sys.argv)
        self.main_window = QMainWindow()
        self.ui = Ui_MainWindow()
        self.ui.setupUi(self.main_window)

        # ----------------------------------------------------------------------
        # init
        self.w = None  # secondary window for flash progress
        self.w_cal = None  # secondary window for calibration adcs progress
        self.is_connected = False
        self.tabs_activation(False)
        self.init()

        # ----------------------------------------------------------------------
        # definitions
        self.serial_connection = SerialConnection()

        # create thread objects and  their signal bindings
        self.thread_con_infos = ReadConnectionInfoThread(self.serial_connection)
        self.thread_con_infos.info_dict.connect(self.update_label)

        self.thread_measurement = MeasurementThread(self.serial_connection)
        self.thread_measurement.info_dict.connect(self.update_measurement_data)

        self.thread_adc = PrgBarThread()
        self.thread_adc.prg_status.connect(self.set_calib_pbar)

        # ----------------------------------------------------------------------
        # Button clicked events
        self.ui.btn_Connect.clicked.connect(self.connect)
        self.ui.btn_Disconnect.clicked.connect(self.disconnect)
        self.ui.btn_Config.clicked.connect(self.write_settings_info)
        self.ui.btn_StartMes.clicked.connect(self.start_measurement)
        self.ui.btn_StopMes.clicked.connect(self.stop_measurement)
        self.ui.btn_log_in.clicked.connect(self.password_check)
        self.ui.btn_HVOnOff.clicked.connect(self.set_highvoltage)
        self.ui.btn_Flash.clicked.connect(self.flash_firmware)
        self.ui.btn_ADC_cal.clicked.connect(self.config_adc)
        self.ui.btn_sendData.clicked.connect(self.send_data)

        # CheckBox chanceState events
        self.ui.chk_enable_measurement.stateChanged.connect(self.enable_measurement)

        # Init Combobox Serial Ports
        self.find_serial_ports()

        # open Main window
        self.main_window.show()

        sys.exit(app.exec_())

    def init(self) -> None:
        """
        Initialization of functions and variables
        :return: None
        """
        # Initialize the configuration file
        filename = "config.json"
        if os.path.exists(filename):
            with open(filename,'r') as f:
                config = json.load(f)
                if "Baudrate" in config:
                    self.ui.le_Baurate.setText(str(config["Baudrate"]))
                else:
                    config["Baudrate"] = 0
                if "MeasurementCount" in config:
                    self.ui.le_showMeasCount.setText(str(config["MeasurementCount"]))
                else:
                    config["MeasurementCount"] = 0
                if "EnableMeasurement" in config:
                    self.enable_measurement(config["EnableMeasurement"])
                    self.ui.chk_enable_measurement.setChecked(config["EnableMeasurement"])
                else:
                    config["EnableMeasurement"] = True
        else:
            config = {}
            config["Baudrate"] = 0
            config["MeasurementCount"] = 0
            config["EnableMeasurement"] = True

        with open(filename, 'w') as f:
            data = json.dumps(config, indent=4)
            f.write(data)

        self.is_measurement_started = False
        # Set current date and time
        current_datetime = QDateTime.currentDateTime()
        self.ui.dateEdit.setDate(current_datetime.date())
        self.ui.timeEdit.setTime(current_datetime.time())

        # Initialize widgets
        self.ui.btn_Disconnect.setEnabled(False)
        self.ui.btn_StopMes.setEnabled(False)

        self.ui.btn_HVOnOff.setVisible(False)
        self.ui.lbl_HV.setVisible(False)
        self.ui.lbl_Measurement.setVisible(False)
        self.ui.lbl_HVonoff.setVisible(False)

        self.ui.chk_temp.setChecked(True)
        self.ui.chk_R.setChecked(True)

        self.ui.btn_HVOnOff.setText("Turn on")
        self.ui.btn_log_in.setText("Log in")

        # Initialize plot variables, functions and axes
        self.readen_lines = 0
        self.figure, self.ax = plt.subplots()
        self.twin1 = self.ax.twinx()
        self.twin2 = self.ax.twinx()
        self.twin3 = self.ax.twinx()
        self.canvas = FigureCanvas(self.figure)
        self.ui.lyt_Graphic.addWidget(self.canvas)
        self.animation = FuncAnimation(self.figure, self.plot_signals, interval=2000)
        self.canvas.draw()

    def connect(self) -> None:
        """
        Sets the connection with the device
        :return: None
        """
        if self.is_connected is False:
            if self.ui.le_Baurate.text() == "":
                self.display_message_box(Severity.CRITICAL, "Missing baud rate value")
            else:
                try:
                    int(self.ui.le_Baurate.text())
                except:
                    self.display_message_box(Severity.CRITICAL,
                                             "Wrong baud rate value type"
                                             + "\n" + "Enter an integer")
                    return
                port_no = self.ui.cb_SelectPort.currentText()
                baud_rate = self.ui.le_Baurate.text()
                self.is_connected = self.serial_connection.connect(port_no, baud_rate)
                if self.is_connected is True:
                    self.start_thread(self.thread_con_infos)
                    self.ui.le_Baurate.setEnabled(not self.is_connected)
                    self.ui.cb_SelectPort.setEnabled(not self.is_connected)
                    self.tabs_activation(self.is_connected)
                    # Write dictionary to file using json.dump()

                    with open("config.json","r") as f:
                        config = json.load(f)
                        config["Baudrate"] = int(self.ui.le_Baurate.text())
                        data = json.dumps(config, indent=4)

                    with open("config.json", "w") as f:
                        f.write(data)

                    # Change Button color
                    self.ui.btn_Connect.setStyleSheet("background-color:rgb(170,255,127); font-size:11pt")
                    self.ui.btn_Connect.setEnabled(False)
                    self.ui.btn_Disconnect.setEnabled(True)
                else:
                    self.display_message_box(Severity.CRITICAL, "Please check your connection settings!")
                print("Connection: ", self.is_connected)

    def disconnect(self) -> None:
        """
        Closes the connection with the device
        :return: None
        """
        if self.is_connected is True:
            self.is_connected = self.serial_connection.disconnect()
            self.ui.le_Baurate.setEnabled(not self.is_connected)
            self.ui.cb_SelectPort.setEnabled(not self.is_connected)
            self.tabs_activation(self.is_connected)
            self.update_label()
            self.ui.btn_Connect.setStyleSheet("background-color:rgb(240,240,240); font-size:11pt")
            self.ui.btn_Connect.setEnabled(True)
            self.ui.btn_Disconnect.setEnabled(False)
            print("Connection: ", self.is_connected)

    def start_measurement(self) -> None:
        """
        Starts measurement for selected parameters on the device
        :return: None
        """
        if not self.is_measurement_started:
            self.ui.btn_StartMes.setEnabled(False)
            self.ui.btn_StopMes.setEnabled(True)
            self.is_measurement_started = True
            self.readen_lines = 0
            self.start_thread(self.thread_measurement)
            self.ui.lbl_Measurement.setVisible(True)

    def stop_measurement(self) -> None:
        """
        Stops measurement for selected parameters on the device
        :return: None
        """
        if self.is_measurement_started:
            self.ui.btn_StartMes.setEnabled(True)
            self.ui.btn_StopMes.setEnabled(False)
            self.is_measurement_started = False
            self.thread_measurement.stop()
            self.thread_measurement.quit()
            self.thread_measurement.wait()
            self.update_measurement_data()
            self.ui.lbl_Measurement.setVisible(False)

    def write_settings_info(self) -> None:
        """
        Writes settings information given by user into dictionary and sends it to the device
        :return: None
        """
        infos = {}
        # Device name
        if self.ui.le_Name.text() == "":
            self.display_message_box(Severity.CRITICAL, "Enter device name")
            return
        elif len(self.ui.le_Name.text()) > 20:
            self.display_message_box(Severity.CRITICAL, "Device name is to long")
            return
        else:
            infos[Command.set_Name.value] = self.ui.le_Name.text()

        # Receiver address
        if (self.ui.le_rcv_1.text() == "" or self.ui.le_rcv_2.text() == ""
                or self.ui.le_rcv_3.text() == "" or self.ui.le_rcv_4.text() == ""
                or self.ui.le_rcv_5.text() == "" or self.ui.le_rcv_6.text() == ""):
            self.display_message_box(Severity.CRITICAL, "Receiver address is not complete")
            return
        else:
            if not (len(self.ui.le_rcv_1.text()) == 2 and len(self.ui.le_rcv_2.text()) == 2
                    and len(self.ui.le_rcv_3.text()) == 2 and len(self.ui.le_rcv_4.text()) == 2
                    and len(self.ui.le_rcv_5.text()) == 2 and len(self.ui.le_rcv_6.text()) == 2):
                self.display_message_box(Severity.CRITICAL, "Check your receiver address length")
                return
            else:
                rcv_addr = (self.ui.le_rcv_1.text() + self.ui.le_rcv_2.text()
                            + self.ui.le_rcv_3.text() + self.ui.le_rcv_4.text()
                            + self.ui.le_rcv_5.text() + self.ui.le_rcv_6.text()).upper()
                if all(c in string.hexdigits for c in rcv_addr):
                    infos[Command.set_rcv_addr.value] = rcv_addr
                else:
                    self.display_message_box(Severity.CRITICAL, "Receiver address isn't hexadecimal")
                    return

        # Logging
        if self.ui.chk_enable_measurement.isChecked():
            if self.ui.rbtn_Nolog.isChecked():
                infos[Command.set_dev_cfg.value] = "0"
            elif self.ui.rbtn_SD.isChecked():
                infos[Command.set_dev_cfg.value] = "1"
            elif self.ui.rbtn_Wlan.isChecked():
                infos[Command.set_dev_cfg.value] = "2"
            elif self.ui.rbtn_SDWlan.isChecked():
                infos[Command.set_dev_cfg.value] = "3"
            else:
                self.display_message_box(Severity.CRITICAL, "Select a logging option")
                return
        else:
            infos[Command.set_dev_cfg.value] = "0"

        # Save the Enable Measurement Selection into configuration file
        with open("config.json", "r") as f:
            config = json.load(f)
            config["EnableMeasurement"] = self.ui.chk_enable_measurement.isChecked()
            data = json.dumps(config, indent=4)
        with open("config.json", "w") as f:
            f.write(data)

        # Date
        infos[Command.set_date.value] = self.ui.dateEdit.date().toString("dd/MM/yy")
        # Time
        infos[Command.set_time.value] = self.ui.timeEdit.time().toString()
        # Alarm
        if self.ui.le_Alarm.text() == "":
            self.display_message_box(Severity.CRITICAL, "Enter alarm value")
            return
        else:
            try:
                int(self.ui.le_Alarm.text())
            except:
                self.display_message_box(Severity.CRITICAL, "Wrong alarm value type." + "\n" + "Enter an integer value")
                return
            if 0 < int(self.ui.le_Alarm.text()) < 40320:
                infos[Command.set_alarm.value] = self.ui.le_Alarm.text()
            else:
                self.display_message_box(Severity.CRITICAL, "Choose a value between 0 and 40320")
                return

        self.ui.btn_Config.setEnabled(False)

        # Start thread to send setting information to the device
        self.thread_settings_infos = WriteSettingsInfoThread(self.serial_connection, infos)
        self.thread_settings_infos.is_sent.connect(self.update_con_infos)
        self.start_thread(self.thread_settings_infos)

    def password_check(self) -> None:
        """
        Checks the password for highVoltage and enables the on/off button
        :return: None
        """
        if self.ui.btn_log_in.text() == "Log in":
            correct_passwort = os.getenv("MESSSYSTEM_HV_PASSWORD")
            if not correct_passwort:
                self.display_message_box(Severity.WARNING, "HV password is not configured (check .env)")
                return
            if self.ui.le_Password.text() == "":
                self.display_message_box(Severity.INFO, "Enter Password to unlock")
            else:
                if self.ui.le_Password.text() == correct_passwort:
                    self.ui.btn_log_in.setText("Log out")
                    self.ui.btn_HVOnOff.setStyleSheet('QPushButton {color: black; font-size: 11pt;}')
                    self.ui.btn_HVOnOff.setVisible(True)
                    self.ui.lbl_HVonoff.setVisible(True)
                    return
                else:
                    self.display_message_box(Severity.WARNING, "Password is incorrect!")
        if self.ui.btn_log_in.text() == "Log out":
            self.serial_connection.write(Command.set_HV_state.value + " 0")
            self.ui.btn_log_in.setText("Log in")
            self.ui.le_Password.setText("")
            self.ui.btn_HVOnOff.setText("Turn on")
            self.ui.btn_HVOnOff.setStyleSheet('QPushButton {color: black; font-size: 11pt;}')
            self.ui.btn_HVOnOff.setVisible(False)
            self.ui.lbl_HVonoff.setVisible(False)
            self.ui.lbl_HV.setVisible(False)

    def set_highvoltage(self) -> None:
        """
        Sets high voltage on/off and toggles the button text
        :return: None
        """
        if self.ui.btn_HVOnOff.text() == "OFF" or self.ui.btn_HVOnOff.text() == "Turn on":
            self.serial_connection.write(Command.set_HV_state.value + " 1")
            self.ui.lbl_HV.setVisible(True)
            self.ui.lbl_HV.setStyleSheet("background-color:rgb(255,241,32)")
            self.ui.btn_HVOnOff.setText("ON")
            self.ui.btn_HVOnOff.setStyleSheet('QPushButton {color: green; font-size: 11pt;}')
            return

        if self.ui.btn_HVOnOff.text() == "ON":
            self.serial_connection.write(Command.set_HV_state.value + " 0")
            self.ui.lbl_HV.setVisible(False)
            self.ui.btn_HVOnOff.setText("OFF")
            self.ui.btn_HVOnOff.setStyleSheet('QPushButton {color: red; font-size: 11pt;}')

    def plot_signals(self, frame) -> None:
        """
        Creates a chart with 4 plots. The Plots can be individually check by checkboxes
        :return: None
        """
        # Check if the measurement has started before updating the plot
        if self.is_measurement_started:
            # Adjust space for the right and bottom margins of the plot
            self.figure.subplots_adjust(left=0.06, right=0.7, bottom=0.15)

            # Clear old data from Axes and TwinAxes
            self.ax.clear()
            self.twin1.clear()
            self.twin2.clear()
            self.twin3.clear()

            # Read data from the CSV file
            self.readen_lines = self.readen_lines + 1

            data = pd.read_csv("data.csv")

            x = data[Variables.time.value]
            y_vhv = data[Variables.VHV.value]
            y_vbat = data[Variables.Vbat.value]
            y_temp = data[Variables.temp.value]
            y_R = data[Variables.R.value]

            # Define how many data is shown in the chart
            if self.ui.chk_showMeas.isChecked() and not self.ui.le_showMeasCount.text() == "":
                try:
                    lines_to_show = int(self.ui.le_showMeasCount.text())
                    if self.readen_lines > lines_to_show:
                        x = x[-lines_to_show:]
                        y_vhv = y_vhv[-lines_to_show:]
                        y_vbat = y_vbat[-lines_to_show:]
                        y_temp = y_temp[-lines_to_show:]
                        y_R = y_R[-lines_to_show:]

                        # Save number of measurement into the configuration file
                        with open("config.json", "r") as f:
                            config = json.load(f)
                            config["MeasurementCount"] = lines_to_show
                            data = json.dumps(config, indent=4)
                        with open("config.json", "w") as f:
                            f.write(data)
                except:
                    self.display_message_box(Severity.CRITICAL, "Number of Measurements has to be an integer.")

            # Adjust the position of the TwinAxes
            self.twin2.spines.right.set_position(("axes", 1.15))
            self.twin3.spines.right.set_position(("axes", 1.3))

            try:
                tkw = dict(size=4, width=1)
                self.ax.set_xlabel('Time (s)')
                self.ax.set_xlim(left=x.iloc[0], right=x.iloc[-1])
            except:
                return

            # Draw lines for each selected variable
            if self.ui.chk_temp.isChecked():
                p1, = self.ax.plot(x, y_temp, "g-", linewidth=0.5)
                self.ax.set_ylabel('Temperature (C°)')
                self.ax.yaxis.label.set_color(p1.get_color())
            self.ax.tick_params(axis='y', colors="green", **tkw)
            self.ax.tick_params(axis='x', **tkw)

            if self.ui.chk_VHV.isChecked():
                p2, = self.twin1.plot(x, y_vhv, "r-", linewidth=0.5)
                self.twin1.set_ylabel("VHV (V)")
                self.twin1.yaxis.label.set_color(p2.get_color())
                self.twin1.yaxis.set_label_coords(1.13, 0.5)
            self.twin1.tick_params(axis='y', colors="red", **tkw)
            self.twin1.set_ylim(245, 255)

            if self.ui.chk_Vbat.isChecked():
                p3, = self.twin2.plot(x, y_vbat, color="orange", linewidth=0.5)
                self.twin2.set_ylabel("Vbat (V)")
                self.twin2.yaxis.label.set_color(p3.get_color())
                self.twin2.yaxis.set_label_coords(1.29, 0.5)
            self.twin2.tick_params(axis='y', colors="orange", **tkw)

            if self.ui.chk_R.isChecked():
                p4, = self.twin3.plot(x, y_R, "b-", linewidth=0.5)
                self.twin3.set_ylabel("R (Ohm)")
                self.twin3.yaxis.label.set_color(p4.get_color())
                self.twin3.yaxis.set_label_coords(1.44, 0.5)
            self.twin3.tick_params(axis='y', colors="blue", **tkw)

            self.canvas.draw()
            self.canvas.flush_events()

    def config_adc(self) -> None:
        """
        Starts the calibration procedure and open progress bar in separate window
        :return: None
        """
        if self.is_measurement_started:
            self.display_message_box(Severity.WARNING,"Calibration cant be done during measurement")
            return
        elif self.ui.btn_HVOnOff.text() == "ON":
            self.display_message_box(Severity.WARNING, "Turn OFF High voltage")
            return
        self.serial_connection.write(Command.cal_ADC.value)
        self.start_thread(self.thread_adc)
        self.disable_btn(self.ui.btn_ADC_cal)
        self.show_calib_progress_window()

    def send_data(self) -> None:
        """
        Sends data
        :return: None
        """
        # TODO: implement disable/enable functionality correctly
        # Hint: (1) disable here, (2) create thread, (3) enable  in another func w.r.t thread signal
        self.serial_connection.write(Command.send_data.value)

    # -------------------------------------------------------------------------------------
    # Thread functions
    def start_thread(self, thread) -> None:
        """
        Starts given threads
        :return: None
        """
        thread.start()

    # -------------------------------------------------------------------------------------
    # Widget control functions
    def find_serial_ports(self) -> None:
        """
        Finds available ports and fills them in the Combobox
        :return: None
        """
        self.ui.cb_SelectPort.clear()
        serialport_infos = QSerialPortInfo.availablePorts()
        for serialport_info in serialport_infos:
            self.ui.cb_SelectPort.addItem(serialport_info.portName())

    def tabs_activation(self, state) -> None:
        """
        Activates or deactivates the tabs
        :return: None
        """
        for i in range(1, self.ui.Tabs.count()):
            self.ui.Tabs.setTabEnabled(i,state)

    def update_label(self, infos=None) -> None:
        """
        Updates labels in connection tab
        :return: None
        """
        if self.is_connected:
            line = infos[Command.get_rcv_addr.value]
            rcv_split = [line[i:i+2] for i in range(0, len(line),2)]
            rcv_result = ":".join(rcv_split)
            self.ui.lbl_ShowRcvAddress.setText(rcv_result)
            self.ui.lbl_ShowMacAddress.setText(infos[Command.show_MAC.value])
            self.ui.lbl_ShowName.setText(infos[Command.get_Name.value])

            match int(infos[Command.get_dev_cfg.value]):
                case 0:
                    self.ui.lbl_ShowLoggin.setText("no logging")
                    self.ui.rbtn_Nolog.setChecked(True)
                case 1:
                    self.ui.lbl_ShowLoggin.setText("SD logging")
                    self.ui.rbtn_SD.setChecked(True)
                case 2:
                    self.ui.lbl_ShowLoggin.setText("WLAN logging")
                    self.ui.rbtn_Wlan.setChecked(True)
                case 3:
                    self.ui.lbl_ShowLoggin.setText("SD & WLAN logging")
                    self.ui.rbtn_SDWlan.setChecked(True)

            self.ui.lbl_ShowDate.setText(infos[Command.get_date.value])
            self.ui.lbl_ShowTime.setText(infos[Command.get_time.value])
            self.ui.lbl_ShowAlarm.setText(infos[Command.get_alarm.value])
            self.ui.le_Name.setText(infos[Command.get_Name.value])
            # Receiver address
            self.ui.le_rcv_1.setText(rcv_split[0])
            self.ui.le_rcv_2.setText(rcv_split[1])
            self.ui.le_rcv_3.setText(rcv_split[2])
            self.ui.le_rcv_4.setText(rcv_split[3])
            self.ui.le_rcv_5.setText(rcv_split[4])
            self.ui.le_rcv_6.setText(rcv_split[5])
            self.ui.le_Alarm.setText(infos[Command.get_alarm.value])

        else:
            self.ui.lbl_ShowMacAddress.setText("")
            self.ui.lbl_ShowRcvAddress.setText("")
            self.ui.lbl_ShowName.setText("")
            self.ui.lbl_ShowLoggin.setText("")
            self.ui.lbl_ShowDate.setText("")
            self.ui.lbl_ShowTime.setText("")
            self.ui.lbl_ShowAlarm.setText("")

    def update_measurement_data(self, infos=None) -> None:
        """
        Updates measurement data in certain interval
        :return: None
        """
        if self.is_measurement_started:
            self.ui.lbl_ShowVHV.setText(infos[Command.get_VHV.value])
            self.ui.lbl_ShowVbat.setText(infos[Command.get_Vbat.value])
            self.ui.lbl_ShowTemp.setText(infos[Command.get_temp.value])
            self.ui.lbl_ShowR.setText(infos[Command.get_R.value])
        else:
            self.ui.lbl_ShowVHV.setText("")
            self.ui.lbl_ShowVbat.setText("")
            self.ui.lbl_ShowTemp.setText("")
            self.ui.lbl_ShowR.setText("")

    def update_con_infos(self, is_sent) -> None:
        """
        Updates connection information
        :return: None
        """
        if is_sent:
            self.start_thread(self.thread_con_infos)
            self.display_message_box(Severity.INFO, "Successfully sent.")
        else:
            self.display_message_box(Severity.CRITICAL,"Device settings couldn't be sent." + "\n"
                                     + "Try again")
        self.ui.btn_Config.setEnabled(True)

    def enable_btn(self) -> None:
        """
        Enables buttons after process is finished
        :return: None
        """
        self.ui.btn_Disconnect.setEnabled(True)
        self.ui.btn_Config.setEnabled(True)
        self.ui.btn_StartMes.setEnabled(True)
        self.ui.btn_StopMes.setEnabled(True)
        self.ui.btn_HVOnOff.setEnabled(True)
        self.ui.btn_ADC_cal.setEnabled(True)
        self.ui.btn_Flash.setEnabled(True)
        self.ui.btn_sendData.setEnabled(True)

    def disable_btn(self, btn_clicked) -> None:
        """
        Disables other buttons w.r.t. clicked button
        :return: None
        """
        self.ui.btn_Disconnect.setEnabled(False)
        self.ui.btn_Config.setEnabled(False)
        self.ui.btn_StartMes.setEnabled(False)
        self.ui.btn_StopMes.setEnabled(False)
        self.ui.btn_HVOnOff.setEnabled(False)

        if btn_clicked == self.ui.btn_ADC_cal:
            self.ui.btn_Flash.setEnabled(False)
            self.ui.btn_sendData.setEnabled(False)
        elif btn_clicked == self.ui.btn_Flash:
            self.ui.btn_ADC_cal.setEnabled(False)
            self.ui.btn_sendData.setEnabled(False)
        elif btn_clicked == self.ui.btn_sendData:
            self.ui.btn_ADC_cal.setEnabled(False)
            self.ui.btn_Flash.setEnabled(False)

    def enable_measurement(self, is_enabled) -> None:
        """
        Enables and disables selecting logging options
        :return: None
        """
        self.ui.rbtn_Nolog.setEnabled(is_enabled)
        self.ui.rbtn_Nolog.setCheckable(is_enabled)
        self.ui.rbtn_Wlan.setEnabled(is_enabled)
        self.ui.rbtn_Wlan.setCheckable(is_enabled)
        self.ui.rbtn_SDWlan.setEnabled(is_enabled)
        self.ui.rbtn_SDWlan.setCheckable(is_enabled)
        self.ui.rbtn_SD.setEnabled(is_enabled)
        self.ui.rbtn_SD.setCheckable(is_enabled)
        self.ui.lbl_Login.setEnabled(is_enabled)

    # -------------------------------------------------------------------------------------
    # Pop-up Widgets
    def display_message_box(self, severity, msg) -> None:
        """
        Displays pop up window with message and severity level for the user
        :return: None
        """
        msgbox = QMessageBox()
        msgbox.setWindowTitle(severity.value)
        msgbox.setText(msg)
        msgbox.textFormat()
        match severity:
            case Severity.INFO:
                msgbox.setIcon(QMessageBox.Information)
            case Severity.WARNING:
                msgbox.setIcon(QMessageBox.Warning)
            case Severity.CRITICAL:
                msgbox.setIcon(QMessageBox.Critical)
        msgbox.setStandardButtons(QMessageBox.Ok)
        msgbox.setStyleSheet(" font-size: 11pt; ")
        msgbox.exec_()

    # -------------------------------------------------------------------------------------
    # Flash Firmware
    def flash_firmware(self) -> None:
        """
        Starts flash firmware process
        :return: None
        """
        fname1, _ = QFileDialog.getOpenFileName(QFileDialog(), 'Open bin file', 'C:\Desktop')
        if fname1 == "":
            self.display_message_box(Severity.INFO, "Firmware flash operation is canceled")
            return
        port = self.ui.cb_SelectPort.currentText()

        filepath = os.path.split(fname1)

        fname2 = os.path.dirname(__file__)+ "/esptool.py"
        if not os.path.exists(fname2):
            self.display_message_box(Severity.CRITICAL, "Not found: esptool.py")
            return

        self.thread_fl = FlashThread(fname1, fname2, port)
        # Disconnection is needed to flash firmware
        self.disconnect()
        self.show_flash_progress_window()
        self.start_thread(self.thread_fl)
        self.thread_fl.prog_state.connect(self.set_flash_pbar)
        self.thread_fl.is_done.connect(self.close_flash_progress_window)
        self.thread_fl.prog_state_txt.connect(self.add_text_plw)

    def show_flash_progress_window(self) -> None:
        """
        Show flash progress in a seperate window
        :return: None
        """
        if self.w is None:
            self.w = FlashProgressWindow()
        else:
            self.w.reset()
        self.w.show()

    def set_flash_pbar(self, val) -> None:
        """
        Sets progress bar level
        :return: None
        """
        self.w.set_pbar(val)

    def add_text_plw(self, text) -> None:
        """
        Adds and shows messages received from the device in flash firmware progress window
        :return: None
        """
        self.w.set_plw(text)

    # -------------------------------------------------------------------------------------
    # ADC Calibration
    def close_flash_progress_window(self, is_done) -> None:
        """
        Closes flash firmware progress window
        :return: None
        """
        if self.w is not None:
            if is_done:
                self.display_message_box(Severity.INFO, "Flash Firmware completed successfully")
            else:
                self.display_message_box(Severity.CRITICAL, "Error during upload!")
            self.w.close()

    def show_calib_progress_window(self) -> None:
        """
        Shows calibration progress in a seperate window
        :return: None
        """
        if self.w_cal is None:
            self.w_cal = CalibrationProgressWindow()
        else:
            self.w_cal.reset()
        self.w_cal.show()

    def set_calib_pbar(self, value) -> None:
        """
        Sets progress bar level
        :return: None
        """
        self.w_cal.set_pbar(int(value / 2))
        if value == 200:
            self.display_message_box(Severity.INFO, "ADC calibration completed")
            self.w_cal.close()
            self.serial_connection.read()
            self.enable_btn()


# -------------------------------------------------------------------------------------
# Secondary windows
class FlashProgressWindow(QWidget):
    """Separate window class for showing flash progress"""
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Flash Firmware")
        self.setGeometry(0, 0, 500, 200)
        layout = QVBoxLayout()
        self.plw = QListWidget()
        self.plw.clear()
        self.plw.setStyleSheet("font-size: 10pt")
        # creating progress bar
        self.pbar = QProgressBar(self)
        self.pbar.setStyleSheet("font-size: 12pt")
        # setting its geometry
        self.pbar.setGeometry(30, 40, 200, 25)
        layout.addWidget(self.pbar)
        layout.addWidget(self.plw)
        self.setLayout(layout)

    def reset(self) -> None:
        """
        Resets progress bar level
        :return: None
        """
        self.pbar.setValue(0)
        self.plw.clear()

    def set_pbar(self, val) -> None:
        """
        Sets progress bar level
        :return: None
        """
        # setting for loop to set value of progress bar
        self.pbar.setValue(val)

    def set_plw(self, text) -> None:
        """
        Adds message into text edit
        :return: None
        """
        self.plw.addItem(text)

class CalibrationProgressWindow(QWidget):
    """Separate window class for showing calibration progress"""
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Calibration ADCs")
        self.setGeometry(0, 0, 300, 100)
        layout = QVBoxLayout()
        # creating progress bar
        self.pbar = QProgressBar(self)
        self.pbar.setStyleSheet("font-size: 12pt")
        # setting its geometry
        self.pbar.setGeometry(30, 20, 80, 25)
        layout.addWidget(self.pbar)
        self.setLayout(layout)

    def reset(self) -> None:
        """
        Resets progress bar level
        :return: None
        """
        self.pbar.setValue(0)

    def set_pbar(self, val) -> None:
        """
        Sets progress bar level
        :return: None
        """
        self.pbar.setValue(val)


if __name__ == "__main__":
    MainWindowExec()
