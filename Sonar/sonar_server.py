import socket
import os
import threading
import time
import shutil
import subprocess
import cv2
import base64
import signal
import re
import ctypes
import psutil
from datetime import datetime
from PIL import Image

global RUNF 

#SONAR
# Start Xvfb on display :99
#subprocess.Popen(['Xvfb', ':99', '-screen', '0', '1024x768x16'])
# Give Xvfb a moment to start
#time.sleep(2)
# Set the DISPLAY environment variable
#os.environ['DISPLAY'] = ':99'

RUNF = {}
head_number = 0

# Directories
#path = '/home/perseo/Desktop/SonarImaging/'
path = "/home/perseo/"
destination = "/home/perseo/"
usb_folder_video = "/Desktop/SonarVideos/"
#png_folder = "/home/perseo/Documents/Scripts/Sonar/build/bin/"
#png_folder = "/home/perseo/sonar_png"

# File Server
ROBOT_IP = '10.42.0.11'
port = 55555
video_port = 56555
BUFF_SIZE = 65536
sonar_socket_address = (ROBOT_IP,port)
sonar_video_socket_address = (ROBOT_IP, video_port)

# File Server
SEPARATOR = '<SEPARATOR>'
file2send = ''
file_client_connected = False
file_sent = False

# Files
file = 'out.son'
file_number = sum(len(files) for _, _, files in os.walk(destination))

# Variables
stop_process = False
process_running = False
sonar_on = False

send_status = False
sonar_process = None
sonar_ready = False
sonar_PID = 0

head_change = False

new_image = False
replay = False
new_replay_image = False
has_path = False
png_ready = False
png_stream_ready = False

#Video saving
png_frame = None
video_frame = None
recording = False
video_number = sum(len(files) for _, _, files in os.walk(usb_folder_video))

window = "SONAR"
font = cv2.FONT_HERSHEY_PLAIN

#Control variable
RUNF[str(sonar_socket_address)] = False
ENCODE_PARAM = [int(cv2.IMWRITE_JPEG_QUALITY), 90]


def get_latest(dirpath, extensions = ('ppm','pgm','son','png','avi')):

    valid_files = [os.path.join(dirpath, filename) for filename in os.listdir(dirpath)]
    valid_files = [f for f in valid_files if '.' in f and f.rsplit('.',1)[-1] in extensions and os.path.isfile(f)]

    if not valid_files:
        raise ValueError("No valid images in %s" %dirpath)
    
    return max(valid_files, key=os.path.getmtime)

#def move_file(file_number):
#    
#    try:
#        new_file_name = f"out_{file_number}.son"
#        new_file_path = os.path.join(destination, new_file_name)
#        shutil.move(path + file, new_file_path)
#        print('File moved')
#    except:
#        print('Unable to move file')

def send_file(client_socket):
    global file_sent

    file2send = get_latest(path)
    filesize = os.path.getsize(file2send)
    client_socket.send(f"{file2send}{SEPARATOR}{filesize}".encode())

    with open(file2send,"rb") as f:

        while True:
            bytes_read = f.read(BUFF_SIZE)
            if not bytes_read:
                break
            client_socket.sendall(bytes_read)

        file_sent = True
        print('File sent')

def delete_file():
    son_folder = "/home/perseo/"
    #son_folder = "/home/perseo/Desktop/SonarFiles/head" + str(head_number) + "/"
    son_number = sum(len(files) for _, _, files in os.walk(son_folder))

    try:
        if os.path.exists("out.son"):
            os.remove("out.son")
            #os.rename("out.son", son_folder + "out_" + str(son_number) + ".son")
        elif os.path.exists("img.pgm"):
            os.remove("img.pgm")
    except Exception as e:
        print("File not found: " +str(e))

def display_frame():
    global destination
    global head_number
   
    try:
        path2display = get_latest(png_folder)
        time.sleep(0.01)
        image = cv2.imread(path2display)       
        cv2.namedWindow(window)        # Create a named window
        cv2.imshow(window, image)
        cv2.waitKey(10)
    except:
        print("Couldnt display frame")

def start_sonar_process():
    global process_running, stop_process

    if not process_running:
        try:
            print("Process running")
            stop_process = False
            process_running = True
            ping_thread = threading.Thread(target = start_ping, args=(), daemon=True)
            ping_thread.start()

            #time.sleep(2.5)
            
            #sonar_process.wait()
            #conversion_thread = threading.Thread(target = conversion, args=(), daemon=True)
            #conversion_thread.start()

            time.sleep(2.5)

            video_stream_thread = threading.Thread(target = sonar_stream, args=(), daemon=True)
            video_stream_thread.start()
        except Exception as e:
            print("Error starting processes: " +str(e))
    else:
        pass

def start_ping():
    global sonar_PID, sonar_process, sonar_ready, head_change
    global head_number
    global stop_process, process_running, send_status

    print("STARTING SONAR PROCESS...")
    print(sonar_PID)
    if sonar_PID:
        try:
            if psutil.pid_exists(sonar_PID):
                os.kill(sonar_PID, signal.SIGKILL)
                print("Ping killed")
        except Exception as e:
            print(f'Error ending ping: {e}')
    else:
        delete_file()
        #command = './sonar_image ' + str(head_number)
        sonar_path = './Documents/Scripts/Sonar/Sonar-FLS-BlueView/build/bin/sonar_image'
        os.environ['LD_LIBRARY_PATH'] = './Documents/Scripts/Sonar/Sonar-FLS-BlueView/build/lib'
        command = [sonar_path, str(head_number)]
        try:
            #sonar_process = subprocess.Popen(command, shell = True)
            #print(command)
            sonar_process = subprocess.Popen(command)
            sonar_process.wait()  # Wait for the process to complete
            print(f'Process completed with return code: {sonar_process.returncode}')
        except Exception as e:
            #print('Error starting ping')
            print(f'Error starting sonar_image: {e}')
        else:
            sonar_PID = sonar_process.pid + 1
            print('sonar_PID: '+str(sonar_PID)+"\n")
            sonar_ready = True
            send_status = True

    while True:
        if stop_process:
            os.kill(sonar_PID, signal.SIGKILL)
            process_running = False
            print("Process killed")
            break
        if head_change:
            delete_file()
            sonar_process = subprocess.Popen(command)
            sonar_process.wait()
            sonar_PID = sonar_process.pid + 1
            print("Ping ready for head: " +str(head_number))
            conversion()
            head_change = False

def conversion():
    global sonar_ready, stop_process
    global destination
    global head_number
    global has_path
    global png_frame, png_folder, png_ready
    global output_png_path

    print('Starting conversion of images\n')
    png_folder = "/home/perseo/sonar_png/"
    #png_folder = "/Documents/Scripts/Sonar/Sonar-FLS-BlueView/build/bin/"

    if stop_process:
        has_path = False
        #break
    if not has_path:
        try:
            path2ppm = "/home/perseo/img.pgm"
            try:
                im_ppm = Image.open(path2ppm)
            except Exception as e:
                    print(f"Error opening image: {e}")
        except Exception as e:
            has_path = False
        else:
            has_path = True
    if has_path and sonar_ready:
        try: 
            path2ppm = "/home/perseo/img.pgm"
            im_ppm = Image.open(path2ppm)
            filename = str(os.path.splitext(os.path.basename(path2ppm))[0])
            now = datetime.now()
            time_str = f"{now.hour}:{now.minute}:{now.second}_"  # Use a different name for the time variable
            output_png_path = os.path.join(png_folder, time_str + filename + ".png")
            im_ppm.save(output_png_path)
            png_frame = cv2.imread(output_png_path)
            #cv2.waitKey(1)

            #os.remove(path2ppm)
            png_ready = True
            print("PNG ready: " + str(png_ready))
    
            """
            new_path_ppm = get_latest(destination)
            if new_path_ppm != path2ppm:
                filename_old = str(os.path.splitext(os.path.basename(path2ppm))[0])
                index_old = re.findall("\d+$",filename_old)
                path2ppm = new_path_ppm
                filename = str(os.path.splitext(os.path.basename(path2ppm))[0])
                index = re.findall("\d+$",filename)
                if int(index[0]) >= int(index_old[0]):
                    now = datetime.now()
                    time = str(now.hour) +":"+ str(now.minute) +":"+ str(now.second) +"_"
                    im_ppm = Image.open(path2ppm)
                    im_ppm.save(png_folder+time+filename+".png") 
                    png_frame= cv2.imread(png_folder+time+filename+".png")

                #os.remove(path2ppm)
                png_ready = True
                print("PNG ready: " + str(png_ready))
            """
        except Exception as e:
            print(f"PNG conversion failed: {e}")
            png_ready = False     

def sonar_stream():
    global RUNF, png_frame, new_image, frame, video_frame, png_ready
    global sonar_ready
    global recording
    global destination
    global first_frame
    global total_img
    global head_number
    global stop_process
    global png_stream_ready

    print('Starting sonar stream\n')

    while True:
        if stop_process:
            break
        if sonar_ready:
            if recording:
                print("Recording...")
                outVid=cv2.VideoWriter('/Desktop/SonarVideos/Video'+str(video_number)+'.avi', cv2.VideoWriter_fourcc(*'XVID'),15,(640, 480))
                while recording:
                    if png_ready:
                        _png_frame = cv2.resize(png_frame,(640,480))
                        rect_frame = cv2.rectangle(_png_frame, (20,60), (105,20), (0,0,0), -1)
                        time_video_frame = cv2.putText(rect_frame, str(datetime.now().strftime("%X")), (20,40), font, 1.25, (255,255,255), 1, cv2.LINE_AA)
                        video_frame = cv2.putText(time_video_frame, str("REC"), (20,60), font, 1.25, (255,255,255), 1, cv2.LINE_AA)
                        outVid.write(video_frame)
                outVid.release()
                print('Recording ended')
            elif png_ready:
                try:
                    resized_frame = cv2.resize(png_frame,(550,350))
                    rect_frame = cv2.rectangle(resized_frame, (20,40), (105,20), (0,0,0), -1)
                    frame = cv2.putText(rect_frame, str(datetime.now().strftime("%X")), (20,40), font, 1.25, (255,255,255), 1, cv2.LINE_AA)
                    png_ready = False
                    png_stream_ready = True
                    print("PNG stream ready...")
                except Exception as e:
                    time.sleep(2)
                    print('Couldnt read frame:' +str(e))
                    pass
                    
def serve_client(client_addr,client_msg):
    global RUNF, frame, video_frame
    global png_folder
    global png_stream_ready

    if client_msg:
        while True:
            if recording:
                try:
                    _video_frame = cv2.resize(video_frame,(550,350))
                    encoded,img = cv2.imencode('.jpg', _video_frame, ENCODE_PARAM)
                    message = base64.b64encode(img)
                    sonar_server_socket.sendto(message,client_addr)
                except Exception as e:
                    print('Could not send image: '+str(e))
                    pass
            elif png_stream_ready:
                try:
                    time.sleep(0.01)
                    #display_frame()
                    encoded,img = cv2.imencode('.jpg', frame, ENCODE_PARAM)
                    message = base64.b64encode(img)
                    sonar_server_socket.sendto(message,client_addr)
                    png_stream_ready = False

                except Exception as e:
                    print('Could not send image: '+str(e))
                    pass
            
            if str(client_addr) in RUNF:
                if  RUNF[str(client_addr)] or RUNF[str(sonar_socket_address)]:
                    break
    RUNF[str(client_addr)] = False

def client_listener_video_record(sonar_video_server_socket):
    t = threading.currentThread()
    print('Looking for replay clients\n')

    sonar_video_server_socket.listen(5)

    while getattr(t, "do_run", True):
            sonar_video_server_socket.settimeout(1)
            try:
                conn, addr = sonar_video_server_socket.accept()
            except socket.timeout:
                pass
            else:            
                thread = threading.Thread(target=handle_replay_client, args=(conn, addr))
                thread.start()

def handle_replay_client(conn,addr):
    global replay
    global send_status

    print(f"[{addr[0]}:{addr[1]}] connected")

    while True:           
        data = conn.recv(1024)
        if not data:
            break
        str_data = data.decode('utf-8')
        if str_data == 'replayON': 
            print("Sending replay..")
            try:
                latest_video = get_latest(usb_folder_video)
            except:
                print('No replay available')
            else:
                try:
                    file_size = os.path.getsize(latest_video)
                    print(file_size)
                
                    conn.send(str.encode("FS:" + str(file_size)))
                    
                    time.sleep(1)

                    with open(latest_video, "rb") as video:
                        c = 0
                        while c < file_size:
                            buffer = video.read(1024)
                            if not buffer:
                                break
                            conn.sendall(buffer)
                            c += len(buffer)
                    print('Replay sent')
                except:
                    print('Error sending video')        


if (__name__ == '__main__'):
    print("STARTING SONAR PROCESS\n")

    sonar_server_socket = socket.socket(socket.AF_INET,socket.SOCK_DGRAM)
    sonar_server_socket.setsockopt(socket.SOL_SOCKET,socket.SO_RCVBUF,BUFF_SIZE)
    sonar_server_socket.bind(sonar_socket_address)

    sonar_video_server_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    sonar_video_server_socket.bind(sonar_video_socket_address)

    video_record_thread = threading.Thread(target=client_listener_video_record, args=(sonar_video_server_socket,))
    video_record_thread.start()

    delete_file()
   #time.sleep(1)

    while True:
        
        time.sleep(0.01)
        if RUNF[str(sonar_socket_address)]:
            print(RUNF)
            break
        try:
            client_msg,addr = sonar_server_socket.recvfrom(BUFF_SIZE)
        except:
            client_msg = False
        if client_msg == b'<CH:1>' and head_number != 1:
            process_running = False
            start_sonar_process()
            #serve_client(addr,client_msg)
            head_change = True
            sonar_ready = False
            head_number = 1
            #destination = '/home/perseo/Desktop/SonarCaptures/'
            #png_folder = '/home/perseo/Documents/Scripts/Sonar/build/bin/'
            #png_folder = "/home/perseo/sonar_png"
            print(client_msg)
        elif client_msg == b'<CH:4>' and head_number != 4:
            process_running = False
            start_sonar_process()
            head_change = True
            sonar_ready = False
            head_number = 4
            #destination = '/home/perseo/Desktop/SonarCaptures/'
            #png_folder = '/home/perseo/Desktop/SonarCaptures/head4_PNG/'
            #png_folder = "/home/perseo/sonar_png"
            print(client_msg)
        elif client_msg == b'REQUEST':
            print(client_msg)
            conversion()
        elif client_msg == b'Connect':
            start_sonar_process()
            process_running = False
            print('Got request from: ',addr,client_msg)
            thread = threading.Thread(target=serve_client, args=(addr,client_msg))
            thread.start()
        elif client_msg == b'Disconnect':
            stop_process = True
            print('Disconnected: ',addr,client_msg)
            RUNF[str(addr)] = True
        elif client_msg == b'recOFF':
            recording = False
        elif client_msg == b'recON':
            recording = True
            print("Starting recording")
        time.sleep(0.1)
    os._exit(1)
