"""Exercise both deployed speech models without reading a microphone."""
from pathlib import Path
from time import monotonic
import io
import re
import wave
import requests
import numpy as np
from scipy.signal import resample_poly

http = requests.Session()
http.trust_env = False
base = "http://127.0.0.1:18002/v1/audio/"


def synthesize(text):
    r = http.post(base+"speech", json=dict(input=text, voice="中文女",
                  model="CosyVoice-300M-SFT", response_format="pcm"), timeout=60)
    r.raise_for_status()
    assert "audio/pcm" in r.headers["content-type"] and "24000" in r.headers["content-type"]
    assert 0 < len(r.content) <= 2880000 and len(r.content) % 2 == 0
    return r.content


def wav(data, rate):
    buffer = io.BytesIO()
    with wave.open(buffer, "wb") as file:
        file.setparams((1, 2, rate, 0, "NONE", ""))
        file.writeframes(data)
    return buffer.getvalue()


def recognize(data):
    samples = np.frombuffer(data, dtype="<i2").astype(np.float32)
    pcm = resample_poly(samples, 2, 3).clip(-32768, 32767).astype("<i2").tobytes()
    r = http.post(base+"transcriptions", data=dict(model="SenseVoiceSmall",
                  language="zh", stream="true"), files={"file": ("audio.wav",
                  wav(pcm, 16000), "audio/wav")}, timeout=20)
    r.raise_for_status()
    return r.json()["text"]


if __name__ == "__main__":
    for i, phrase in enumerate(["请告诉我画面中的数字是多少。", "请用鼠标指出病灶位置，并分析这张图片。", "画面中的数字是417。"]):
        start = monotonic()
        data = synthesize(phrase)
        mid = monotonic()
        text = recognize(data)
        print(phrase, text, "TTS", round(mid-start, 2), "ASR", round(monotonic()-mid, 2))
        Path(__file__).with_name(f"sample-{i}.wav").write_bytes(wav(data, 24000))
        if re.sub(r"\W", "", text) != re.sub(r"\W", "", phrase):
            raise RuntimeError("Transcript differs from the test sentence")
