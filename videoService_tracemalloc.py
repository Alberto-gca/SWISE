import datetime, os, threading, socket, tracemalloc
import gi
gi.require_version('Gst', '1.0')
from gi.repository import Gst, GObject
from pyftpdlib.authorizers import DummyAuthorizer
from pyftpdlib.handlers import FTPHandler
from pyftpdlib.servers import FTPServer
from config import SW1_ip, ftp_port, GCS_ip, LTE_SW1_ip
import matplotlib.pyplot as plt
import time

# --- Inicializar tracemalloc ---
tracemalloc.start()

# --- Listas para guardar la memoria a lo largo del tiempo ---
memory_times = []
memory_current = []
memory_peak = []

def print_memory_stats(label):
    """Muestra el uso de memoria actual y el pico."""
    current, peak = tracemalloc.get_traced_memory()
    print(f"[{label}] Memoria actual: {current / 1024 / 1024:.2f} MB | Pico: {peak / 1024 / 1024:.2f} MB")

def monitor_memory(interval=5):
    """Hilo que imprime y guarda el uso de memoria cada 'interval' segundos."""
    global memory_times, memory_current, memory_peak
    start_time = time.time()
    while True:
        current, peak = tracemalloc.get_traced_memory()
        elapsed = time.time() - start_time
        memory_times.append(elapsed)
        memory_current.append(current / 1024 / 1024)
        memory_peak.append(peak / 1024 / 1024)
        print(f"[Memory Monitor] Memoria actual: {current / 1024 / 1024:.2f} MB | Pico: {peak / 1024 / 1024:.2f} MB")
        time.sleep(interval)

def plot_memory_usage():
    """Genera una gráfica de la memoria utilizada a lo largo del tiempo."""
    plt.figure(figsize=(10, 5))
    plt.plot(memory_times, memory_current, label='Memoria actual (MB)')
    plt.plot(memory_times, memory_peak, label='Pico de memoria (MB)', linestyle='--')
    plt.xlabel("Tiempo (s)")
    plt.ylabel("Memoria (MB)")
    plt.title("Evolución de la memoria del programa")
    plt.legend()
    plt.grid(True)
    plt.tight_layout()
    plt.show()

FTP_IP = SW1_ip
FTP_PORT = ftp_port
FTP_USER = "gcs"
FTP_PASSWORD = "fundacion_tech"

local_ip = "127.0.0.1"
destination_ip = "10.42.0.1"
destination_port = "5600"

WIFI = 5
LTE = 6

Gst.init(None)

time_now = datetime.datetime.now()
video_path = f"/home/perseo/Documents/Videos/Videos_{time_now.day}-{time_now.month}-{time_now.year}_{time_now.hour}:{time_now.minute}:{time_now.second}/"
video_location = video_path + "Video_%03d.mkv"
video_folder = os.mkdir(video_path)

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

    print_memory_stats("Antes de iniciar FTPServer")
    snapshot_ftp_start = tracemalloc.take_snapshot()

    server.max_cons = 256
    server.max_cons_per_ip = 5
    server.serve_forever()

    snapshot_ftp_end = tracemalloc.take_snapshot()
    top_stats = snapshot_ftp_end.compare_to(snapshot_ftp_start, 'lineno')
    print("[Cambios de memoria durante FTPServer (Top 5)]")
    for stat in top_stats[:5]:
        print(stat)
    print_memory_stats("Después de FTPServer")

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

        snapshot_mode_before = tracemalloc.take_snapshot()

        print(f"Received IP change request: {data}")
        MODE = int(data)

        if MODE == WIFI:
            stream_sink.set_property('host', GCS_ip)
            print(f"Destination IP updated to: 10.42.0.1")
        elif MODE == LTE:
            stream_sink.set_property('host', LTE_SW1_ip)
            print(f"Destination IP updated to: 192.168.1.100")

        snapshot_mode_after = tracemalloc.take_snapshot()
        top_stats = snapshot_mode_after.compare_to(snapshot_mode_before, 'lineno')
        print("[Cambios de memoria por cambio de modo (Top 3)]")
        for stat in top_stats[:3]:
            print(stat)

    conn.close()

def main():    
    print(f"Starting camera stream...\n")
    snapshot_before_pipeline = tracemalloc.take_snapshot()

    pipeline = Gst.parse_launch(
        f"v4l2src ! videoconvert ! videoscale ! video/x-raw,width=480,height=360,framerate=30/1 ! tee name=t "
        f"t. ! queue ! nvvidconv ! omxh264enc ! video/x-h264,stream-format=byte-stream ! rtph264pay ! udpsink name=local_sink host={local_ip} port={destination_port} "
        f"t. ! queue ! clockoverlay time-format=%e/%m/%Y-%H:%M:%S shaded-background=true font-desc='Sans,36' ! textoverlay text=LIVE valignment=top halignment=right color=0xFFFF0000 font-desc='Sans,36' ! nvvidconv ! omxh264enc bitrate=500000 iframeinterval=10 ! video/x-h264,stream-format=byte-stream ! rtph264pay ! udpsink name=stream_sink host={destination_ip} port={destination_port} "
        f"t. ! queue ! nvvidconv ! omxh264enc ! splitmuxsink max-size-time=32000000000 location={video_location} "
    )

    snapshot_after_pipeline = tracemalloc.take_snapshot()
    top_stats = snapshot_after_pipeline.compare_to(snapshot_before_pipeline, 'lineno')
    print("[Cambios de memoria al crear pipeline (Top 5)]")
    for stat in top_stats[:5]:
        print(stat)
    print_memory_stats("Después de crear pipeline")

    pipeline.set_state(Gst.State.PLAYING)
    stream_sink = pipeline.get_by_name('stream_sink')

    print(f"Camera stream ready\n")

    bus = pipeline.get_bus()
    bus.add_signal_watch()
    bus.connect("message", on_playing, pipeline)

    return pipeline, stream_sink

if __name__ == '__main__':

    ftp_thread = threading.Thread(target=start_ftp_server, args=(video_path,), daemon=True)
    ftp_thread.start()

    pipeline, stream_sink = main()

    modeThread = threading.Thread(target=modeChange, args=(stream_sink,), daemon=True)
    modeThread.start()

    # Hilo de monitoreo de memoria
    memory_thread = threading.Thread(target=monitor_memory, args=(5,), daemon=True)
    memory_thread.start()

    loop = GObject.MainLoop()
    try:
        loop.run()
    except KeyboardInterrupt:
        loop.quit()
        pipeline.set_state(Gst.State.NULL)
        print("[Programa finalizado] Monitor de memoria detenido.")

        # Mostrar gráfica de memoria
        plot_memory_usage()

        tracemalloc.stop()
