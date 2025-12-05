import cv2, socket
import numpy as np
import base64
from tkinter import *
from PIL import Image, ImageTk
import threading
import os
import struct
import time

BUFF_SIZE = 65536

#Sonar socket info
host_ip = '10.42.0.203'
port = 55555
video_port = 56555
video_socket_address = (host_ip, video_port)
video_selected = -1

message = b''
data_recv = b''
payload_size = struct.calcsize(">L")
sonar_feed_conn = True

#Control variables
head_number = 1
head_change = False

sonar_on = False
rec_on = False
save_images = False
shut_down = False
display = False
replay = False
video_request = False
recorder_connected = False

replay_folder = "/home/perseo/Desktop/SonarReplays/"

#Display
window = Tk()
window.overrideredirect(True)
window.attributes('-topmost',True)
window.geometry('%dx%d+%d+%d' % (550,350,1017,520))
display1 = Label(window, borderwidth=-2)
display1.grid()

# Overlay
overlay_head_1 = '/home/perseo/Desktop/Overlays/overlay_10m.png'
overlay_head_4 = '/home/perseo/Desktop/Overlays/overlay_40m.png'

_overlay_40m = cv2.imread(overlay_head_4)
_overlay_10m = cv2.imread(overlay_head_1)

overlay_40m = cv2.resize(_overlay_40m, (550,350))
overlay_10m = cv2.resize(_overlay_10m, (550,350))

def display_buttons():
    global SAVE_button
    global REC_button
    global PLAY_button
    global VIDEO_button
    global REQUEST_button
    global label

    root = Tk()
    root.attributes('-topmost', True)
    root.overrideredirect(True)
    root.geometry('%dx%d+%d+%d' % (600,25,990,475))
    
    ON_button = Button(root, text="ON", command=set_sonar_on)
    ON_button.pack(side=LEFT)
    
    OFF_button = Button(root, text="OFF", command=set_sonar_off)
    OFF_button.pack(side=LEFT)

    REQUEST_button = Button(root, text="REQ", command=image_request)
    REQUEST_button.pack(side=LEFT)

    head1_button = Button(root, text="10m", command=set_head_1)
    head1_button.pack(side=LEFT)
    
    head4_button = Button(root, text="40m", command=set_head_4)
    head4_button.pack(side=LEFT)

    REC_button = Button(root, text="REC Vid", command=set_sonar_rec)
    REC_button.pack(side=LEFT)

    VIDEO_button = Button(root, text="SEND Vid", command=video_replay)
    VIDEO_button.pack(side=LEFT)

    PLAY_button = Button(root, text="PLAY", command=play)
    PLAY_button.pack(side=LEFT)

    PREV_button = Button(root, text="<", command=prev_video)
    PREV_button.pack(side=LEFT)

    NEXT_button = Button(root, text=">", command=next_video)
    NEXT_button.pack(side=LEFT)

    label = Label(root, text="Select video")
    label.pack()

    root.mainloop()

def set_head_1():
    global head_number
    global head_change

    try:
        message = b'<CH:1>'
        sonar_client_socket.sendto(message,(host_ip,port))
        print(message)
        head_number = 1
        head_change = True
    except:
        print("Couldnt send command")

def set_head_4():
    global head_number
    global head_change

    try:
        message = b'<CH:4>'
        sonar_client_socket.sendto(message,(host_ip,port))
        print(message)
        head_number = 4
        head_change = True
    except:
        print("Couldnt send command")

def prev_video():
    global video_selected
    global num_videos
    global label

    num_videos = sum(len(files) for _, _, files in os.walk(replay_folder))

    if num_videos == 0:
        label["text"] = "No videos"
    elif video_selected - 1 >= 0:
        video_selected = video_selected - 1
        label["text"] = "video" + str(video_selected)

def next_video():
    global video_selected
    global num_videos
    global label

    num_videos = sum(len(files) for _, _, files in os.walk(replay_folder))

    if num_videos == 0:
        label["text"] = "No videos"
    elif video_selected + 1 < num_videos:
        video_selected = video_selected + 1
        label["text"] = "video" + str(video_selected)

def play():
    global video_selected
    global cap
    global sonar_on
    global replay
    global shut_down
    global PLAY_button
    

    video = "/home/perseo/Desktop/SonarReplays/video_"+str(video_selected)+".avi"
    cap = cv2.VideoCapture(video)

    if sonar_on:
        shut_down = True

    replay = True
    PLAY_button.config(background='yellow')

def set_sonar_off():
    global shut_down

    shut_down = True
    message = b'Disconnect'
    sonar_client_socket.sendto(message,(host_ip,port))

def set_sonar_on():
    global sonar_on
    global display

    sonar_on = True
    display = True
    message = b'Connect'
    sonar_client_socket.sendto(message,(host_ip,port))

def set_sonar_rec():
    global sonar_on
    global REC_button
    global rec_on
    global shut_down

    if rec_on:
            try:
                message = b'recOFF'
                sonar_client_socket.sendto(message,(host_ip,port))
            except:
                print('Could not send record message')
            else:
                REC_button.config(background='#F0F0F0')
                rec_on = False  
    elif not rec_on:
            try:
                message = b'recON'
                sonar_client_socket.sendto(message,(host_ip,port))
            except:
                print('Could not send record message')
            else:
                REC_button.config(background='red')
                rec_on = True
                #if sonar_on:
                    #shut_down = True

def image_request():
    global REQUEST_button

    try:
        message = b'REQUEST'
        sonar_client_socket.sendto(message,(host_ip,port))
        print(message)
        VIDEO_button.config(background='green')
    except:
        print("Couldnt send command")

def video_replay():
    global video_request
    global recorder_connected
    global VIDEO_button

    if not video_request and recorder_connected:
        try:
            message = 'replayON'
            record_video_socket.send(str.encode(str(message)))
        except:
            print('Error requesting replay')
        else:
            VIDEO_button.config(background='yellow')
            video_request = True

def display_frame():
    global frame
    global head_number
    global replay

    if head_number == 1 and not replay: 
        image = cv2.addWeighted(frame, 1, overlay_10m, 0.5, 0)
    elif head_number == 4 and not replay:
        image = cv2.addWeighted(frame, 1, overlay_40m, 0.5, 0)
    elif head_number == 1 and replay: 
        _image = cv2.resize(frame,(550,350))
        image = cv2.addWeighted(_image, 1, overlay_10m, 0.5, 0)
    elif head_number == 4 and replay: 
        _image = cv2.resize(frame,(550,350))
        image = cv2.addWeighted(_image, 1, overlay_40m, 0.5, 0)

    img = Image.fromarray(image)
    imgtk = ImageTk.PhotoImage(master = display1, image = img)
    display1.imgtk = imgtk
    display1.configure(image=imgtk)
    display1.update_idletasks()
    display1.update()

def replay_client():
    global video_request
    global recorder_connected
    global REQUEST_button
    global video_selected
    global label

    print("Connecting to video server...\n")

    while True:
        while not recorder_connected:
            try:
                record_video_socket.connect(video_socket_address)
                recorder_connected = True
                print("Recorder server connected\n")
            except socket.error:
                print("Recorder server unreachable")
                time.sleep(1.5)
        
        if recorder_connected and video_request:
            try:
                label["text"] = "RECEIVING"             
                print('Receiving video')
                file_size = record_video_socket.recv(400).decode()
                print('Video size: ' +file_size+ ' Bytes')

                replay_number = sum(len(files) for _, _, files in os.walk(replay_folder))
                with open('/home/perseo/Desktop/SonarReplays/video_'+str(replay_number)+'.avi', 'wb') as video:
                    c = 0
                    while c < int(file_size):
                        data = record_video_socket.recv(1024)
                        if not data:
                            break
                        video.write(data)
                        c += len(data)
                        #print(c)
                print('Done receiving')
                video_request = False
                REQUEST_button.config(background='#F0F0F0')
                label["text"] = "VID READY"             
            except Exception as e:
                print('Error receiving video: ' +str(e))
                video_request = False
                REQUEST_button.config(background='#F0F0F0')
                label["text"] = "ERROR"  

if (__name__ == '__main__'):

    sonar_client_socket = socket.socket(socket.AF_INET,socket.SOCK_DGRAM)
    sonar_client_socket.setsockopt(socket.SOL_SOCKET,socket.SO_RCVBUF,BUFF_SIZE)
    sonar_client_socket.sendto(message,(host_ip,port))

    record_video_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)

    display_buttons_thread = threading.Thread(target=display_buttons, args=())
    display_buttons_thread.start()

    replay_thread = threading.Thread(target=replay_client ,args=())
    replay_thread.start()

    while True:
        if sonar_on:
            if display:
                window.deiconify()
            packet,_ = sonar_client_socket.recvfrom(BUFF_SIZE)
            data = base64.b64decode(packet,' /')
            npdata = np.fromstring(data,dtype=np.uint8)
            frame_bgr = cv2.imdecode(npdata,1)
            frame = cv2.cvtColor(frame_bgr, cv2.COLOR_BGR2RGB)
            display_frame()
            if shut_down:
                window.withdraw()
                sonar_on = False
                shut_down = False
        if replay:
            window.deiconify()
            if not cap.isOpened():
                label["text"] = "ERROR"
            else:
                label["text"] = "PLAYING"
            while cap.isOpened():
                ret, _frame = cap.read()
                if ret:
                    frame = cv2.cvtColor(_frame, cv2.COLOR_BGR2RGB)
                    display_frame()
                else:
                    replay = False
                    break
            PLAY_button.config(background='#F0F0F0')
            label["text"] = "video" + str(video_selected)                
            cap.release()
            replay = False
            window.withdraw() 
