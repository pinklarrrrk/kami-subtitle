import sys
import unittest
import queue
import threading
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import mic_caption


class InputDeviceTests(unittest.TestCase):
    def setUp(self):
        self.devices = [
            {"name": "Headset", "hostapi": 0, "max_input_channels": 1},
            {"name": "Speakers", "hostapi": 0, "max_input_channels": 0},
            {"name": "Headset", "hostapi": 1, "max_input_channels": 1},
        ]

    def test_only_inputs_and_distinguish_audio_interfaces(self):
        with patch("sounddevice.query_devices", return_value=self.devices), patch(
            "sounddevice.query_hostapis", return_value=[{"name": "MME"}, {"name": "WASAPI"}]
        ):
            self.assertEqual(mic_caption.input_devices(), {"Headset [MME]": 0, "Headset [WASAPI]": 2})

    def test_resolves_name_again_after_device_numbers_change(self):
        with patch.object(mic_caption, "input_devices", return_value={"Headset [WASAPI]": 7}):
            self.assertEqual(mic_caption.input_device("Headset [WASAPI]"), 7)

    def test_default_and_unplugged_device(self):
        self.assertIsNone(mic_caption.input_device(""))
        with patch.object(mic_caption, "input_devices", return_value={}):
            with self.assertRaisesRegex(ValueError, "输入设备"):
                mic_caption.input_device("Unplugged [WASAPI]")

    def test_selected_device_is_used_to_open_recording(self):
        stop, results = threading.Event(), queue.Queue()
        with patch.object(mic_caption, "load_recognizer"), patch.object(
            mic_caption, "input_devices", return_value={"Headset [WASAPI]": 7}
        ), patch("sounddevice.query_devices", return_value={"name": "Headset", "default_samplerate": 48000}), patch(
            "sounddevice.RawInputStream"
        ) as recording:
            recording.return_value.__enter__.side_effect = lambda: stop.set()
            mic_caption.recognize(stop, results, -65, "Headset [WASAPI]")
            recording.assert_called_once_with(device=7, samplerate=48000, channels=1, dtype="int16")
            self.assertEqual(results.get_nowait()[1], "ready")


if __name__ == "__main__":
    unittest.main()
