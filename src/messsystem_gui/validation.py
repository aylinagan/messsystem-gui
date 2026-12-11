import string

def check_device_name(name:str) -> str:
    if name == "":
        raise ValueError("Enter device name")
    if len(name) > 20:
        raise ValueError("Device name is to long")
    return name

# Receiver address
def check_receiver_adress(
    rcv_1: str, rcv_2: str, rcv_3: str, 
    rcv_4: str, rcv_5: str, rcv_6: str) -> str:
    
    parts = (rcv_1, rcv_2, rcv_3, rcv_4, rcv_5, rcv_6)
    if any(part == "" for part in parts):
        raise ValueError("Receiver address is not complete")

    if not all(len(part) == 2 for part in parts):
        raise ValueError("Check your receiver address length")

    rcv_addr = "".join(parts).upper()
    
    if not all(c in string.hexdigits for c in rcv_addr):
        raise ValueError("Receiver address isn't hexadecimal")    
    else:
        return rcv_addr

# Check Alarm value
def check_alarm(alarm:str)-> str:
    if alarm == "":
        raise ValueError("Enter alarm value")
    try: 
       alarm_int = int(alarm)
    except ValueError:
        raise ValueError("Wrong alarm value type." + "\n" + "Enter an integer value")
    if not 0 < alarm_int < 40320:
        raise ValueError("Choose a value between 0 and 40320")    
    return alarm

def check_baudrate(baudrate:str) -> int:
    if baudrate == "":
        raise ValueError("Missing baud rate value")
    try:
        baudrate_int = int(baudrate)
    except ValueError:
        raise ValueError("Wrong baud rate value type"
                         + "\n" + "Enter an integer")
    return baudrate_int

