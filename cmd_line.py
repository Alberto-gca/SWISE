import serial
import threading

# COM with the onboard MCU
arduino = serial.Serial(
    port="/dev/ttyTHS1",
    baudrate=250000,
    bytesize=serial.EIGHTBITS,
    parity=serial.PARITY_NONE,
    stopbits=serial.STOPBITS_TWO,
    timeout=.2
)


def mcu_write(x):
    arduino.write(bytes(x, 'utf-8'))

def mcu_reader(serial_port):
    while True:
        while serial_port.in_waiting > 0:
            try:
                data = serial_port.readline().decode('utf-8').rstrip('\r\n')
            except:
                print("Failed to decode line.\n")
                break
            else:
                print(data)

    file.close()



if (__name__ == '__main__'):

    mcu_thread = threading.Thread(target=mcu_reader, args=(arduino,))
    mcu_thread.start()
    
    while True:
        num = input() # Taking input from user
        mcu_write(num)