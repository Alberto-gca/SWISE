import numpy as np
import gi
gi.require_version('Gst', '1.0')
from gi.repository import Gst

class VideoReceiver():

    def __init__(self, port=5600):
        
        Gst.init(None)

        self.port = port
        self._frame = None

        self.pipeline = (
            "udpsrc port=5600 ! application/x-rtp, payload=96 ! rtph264depay ! h264parse "
            "! nvv4l2decoder ! decodebin ! nvvidconv ! video/x-raw,format=(string)BGRx,width=480,height=360 "
            "! videoconvert ! video/x-raw,format=(string)RGB ! appsink emit-signals=true sync=false max-buffers=2 drop=true"
        )

        self.run()

    def start_gst(self):

        self.video_pipe = Gst.parse_launch(self.pipeline)
        self.video_pipe.set_state(Gst.State.PLAYING)
        self.video_sink = self.video_pipe.get_by_name('appsink0')

    @staticmethod
    def gst_to_opencv(sample):

        buf = sample.get_buffer()
        caps = sample.get_caps()
        array = np.ndarray(
            (
                caps.get_structure(0).get_value('height'),
                caps.get_structure(0).get_value('width'),
                3
            ),
            buffer=buf.extract_dup(0, buf.get_size()), dtype=np.uint8)
        return array

    def frame(self):

        return self._frame

    def frame_available(self):

        return type(self._frame) != type(None)
    
    def run(self):

        self.start_gst()
        self.video_sink.connect('new-sample', self.callback)

    def callback(self, sink):
        
        sample = sink.emit('pull-sample')
        new_frame = self.gst_to_opencv(sample)
        self._frame = new_frame

        return Gst.FlowReturn.OK