import io
import unittest
import wave
from unittest import mock

from audio import SoundManager, _build_wav_bytes


class TestAudio(unittest.TestCase):
    def test_build_wav_bytes_encodes_mono_16_bit_pcm(self) -> None:
        encoded = _build_wav_bytes([-1.0, 0.0, 1.0], sample_rate=8000)

        with wave.open(io.BytesIO(encoded), "rb") as wav_file:
            self.assertEqual(wav_file.getnchannels(), 1)
            self.assertEqual(wav_file.getsampwidth(), 2)
            self.assertEqual(wav_file.getframerate(), 8000)
            self.assertEqual(wav_file.getnframes(), 3)
            self.assertEqual(wav_file.readframes(3), b"\x01\x80\x00\x00\xff\x7f")

    def test_audio_platform_error_does_not_prevent_game_startup(self) -> None:
        with (
            mock.patch("pygame.mixer.get_init", return_value=None),
            mock.patch("pygame.mixer.init", side_effect=RuntimeError("audio unavailable")),
        ):
            sound = SoundManager()

        self.assertFalse(sound.available)


if __name__ == "__main__":
    unittest.main()
