import datetime, os, threading, socket
import gi
gi.require_version('Gst', '1.0')
from gi.repository import Gst, GObject
from pyftpdlib.authorizers import DummyAuthorizer
from pyftpdlib.handlers import FTPHandler
from pyftpdlib.servers import FTPServer
from config import SW1_ip, ftp_port, GCS_ip, LTE_SW1_ip, LTE_GCS_ip

FTP_IP = SW1_ip
FTP_PORT = ftp_port
FTP_USER = "gcs"
FTP_PASSWORD = "fundacion_tech"

local_ip = "127.0.0.1"
destination_ip = GCS_ip
destination_port = "5600"

WIFI = 5
LTE = 6

Gst.init(None)

time = datetime.datetime.now()

video_path = f"/home/perseo/Documents/Videos/Videos_{str(time.day)}-{str(time.month)}-{time.year}_{time.hour}:{time.minute}:{time.second}/"
video_location = video_path + "Video_%03d.mkv"
video_folder = os.mkdir(video_path)

#image_path = f"/home/perseo/Documents/Captures/Captures_{str(time.day)}-{str(time.month)}-{time.year}_{time.hour}:{time.minute}:{time.second}/"
#image_location = image_path + "Image_%03d.jpeg"
#image_folder = os.mkdir(image_path)

def on_playing(bus, message, pipeline):
    if message.type == Gst.MessageType.ERROR:
        err, debug = message.parse_error()
        print("Error:", err, debug)
        pipeline.set_state(Gst.State.NULL)

def start_ftp_server(video_path):

    print(f"Starting FTP Server... \n")

    authorizer = DummyAuthorizer()
    authorizer.add_user(FTP_USER, FTP_PASSWORD, video_path, perm='elradfmw')
    authorizer.add_user('admin', FTP_PASSWORD, video_path, perm='elradfmw')
    handler = FTPHandler
    handler.authorizer = authorizer

    address = (FTP_IP, FTP_PORT)
    server = FTPServer(address, handler)

    server.max_cons = 256
    server.max_cons_per_ip = 5
    server.serve_forever()

    print(f"FTP Server ready\n")

def modeChange(stream_sink):
    server_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    server_socket.bind((local_ip, 8080))
    server_socket.listen(1) 

    conn, addr = server_socket.accept()
    print(f"Connection established with {addr} for MODE change")

    while True:
        data = conn.recv(1024).decode('utf-8')

        if not data:
            print("Connection closed by the client.")
            break
        

        print(f"Received IP change request: {data}")
        MODE = int(data)

        if MODE == WIFI:
            stream_sink.set_property('host', GCS_ip)
            print(f"Destination IP updated to: {GCS_ip}")
        elif MODE == LTE:
            stream_sink.set_property('host', LTE_GCS_ip)
            print(f"Destination IP updated to: {LTE_GCS_ip}")

    conn.close()

def main():    
    print(f"Starting camera stream...\n")

    pipeline = Gst.parse_launch(
        f"v4l2src ! videoconvert ! videoscale ! video/x-raw,width=480,height=360,framerate=30/1 ! tee name=t "
        f"t. ! queue ! nvvidconv ! omxh264enc ! video/x-h264,stream-format=byte-stream ! rtph264pay ! udpsink name=local_sink host={local_ip} port={destination_port} "
        f"t. ! queue ! clockoverlay time-format=%e/%m/%Y-%H:%M:%S shaded-background=true font-desc='Sans,36' ! textoverlay text=LIVE valignment=top halignment=right color=0xFFFF0000 font-desc='Sans,36' ! nvvidconv ! omxh264enc bitrate=500000 iframeinterval=10 ! video/x-h264,stream-format=byte-stream ! rtph264pay ! udpsink name=stream_sink host={destination_ip} port={destination_port} "
        f"t. ! queue ! nvvidconv ! omxh264enc ! splitmuxsink max-size-time=32000000000 location={video_location} "
    )

    # pipeline = Gst.parse_launch(
    #     f"uridecodebin uri=file:///home/perseo/Video_UTEK_cortado.mp4 ! queue ! nvvidconv ! video/x-raw,width=480,height=360 ! videorate ! video/x-raw,framerate=30/1 ! tee name=t "
    #     f"t. ! queue ! nvvidconv ! omxh264enc ! video/x-h264,stream-format=byte-stream ! rtph264pay ! udpsink name=local_sink host={local_ip} port={destination_port} "
    #     f"t. ! queue ! clockoverlay time-format=%e/%m/%Y-%H:%M:%S shaded-background=true font-desc='Sans,36' ! textoverlay text=LIVE valignment=top halignment=right color=0xFFFF0000 font-desc='Sans,36' ! nvvidconv ! omxh264enc bitrate=500000 iframeinterval=10 ! video/x-h264,stream-format=byte-stream ! rtph264pay ! udpsink name=stream_sink host={destination_ip} port={destination_port} "
    #     f"t. ! queue ! nvvidconv ! omxh264enc ! splitmuxsink max-size-time=32000000000 location={video_location} "
    # )

    # pipeline = Gst.parse_launch(
    # f"nvv4l2camerasrc device=/dev/video0 ! video/x-raw,width=480s,height=360,framerate=(fraction)30/1  ! tee name=t "
    # f"t. ! queue ! nvvidconv ! omxh264enc ! video/x-h264,stream-format=byte-stream ! rtph264pay ! udpsink name=local_sink host={local_ip} port={destination_port} "
    # f"t. ! queue ! clockoverlay time-format=%e/%m/%Y-%H:%M:%S shaded-background=true font-desc='Sans,36' ! textoverlay text=LIVE valignment=top halignment=right color=0xFFFF0000 font-desc='Sans,36' ! nvvidconv ! omxh264enc bitrate=500000 iframeinterval=10 ! video/x-h264,stream-format=byte-stream ! rtph264pay ! udpsink name=stream_sink host={destination_ip} port={destination_port} "
    # f"t. ! queue ! nvvidconv ! omxh264enc ! splitmuxsink max-size-time=32000000000 location={video_location} "
    # )

    pipeline.set_state(Gst.State.PLAYING)   
    
    stream_sink = pipeline.get_by_name('stream_sink')

    print(f"Camera stream ready\n")

    bus = pipeline.get_bus()
    bus.add_signal_watch()
    bus.connect("message", on_playing, pipeline)

    return pipeline, stream_sink


if __name__ == '__main__':

    ftp_thread = threading.Thread(target=start_ftp_server, args=(video_path,), daemon = True)
    ftp_thread.start()

    pipeline, stream_sink = main()

    modeThread = threading.Thread(target=modeChange, args=(stream_sink,), daemon=True)
    modeThread.start()

    loop = GObject.MainLoop()
    try:
        loop.run()
    except KeyboardInterrupt:
        loop.quit()
        pipeline.set_state(Gst.State.NULL)
