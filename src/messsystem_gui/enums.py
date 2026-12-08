from enum import Enum


class Severity(Enum):
    INFO = "Info"
    WARNING = "Warning"
    CRITICAL = "Critical"


class Command(Enum):
    get_temp = "get_temp"
    get_R = "get_R"
    show_MAC = "show_MAC"
    echo = "echo"
    cal_ADC = "cal_ADC1"
    get_Vbat = "get_Vbat"
    get_VHV = "get_VHV"
    send_data = "send_data"
    set_Name = "set_name"
    set_rcv_addr = "set_rcv-addr"
    set_time = "set_time"
    set_date = "set_date"
    set_alarm = "set_alarm"
    set_HV_state = "set_HV-state"
    set_dev_cfg = "set_dev_cfg"
    get_Name = "get_name"
    get_rcv_addr = "get_rcv-addr"
    get_time = "get_time"
    get_date = "get_date"
    get_alarm = "get_alarm"
    get_dev_cfg = "get_dev_cfg"


class Variables(Enum):
    time = "time"
    temp = "temp"
    VHV = "VHV"
    Vbat = "Vbat"
    R = "R"
