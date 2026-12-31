"""Verify streaming, interrupted HTTP playback and the next request without a microphone."""
from time import monotonic
from check import http, base, recognize


def measure(text, cancel=False):
    start = monotonic()
    with http.post(base+"speech", json=dict(input=text, voice="中文女",
                   model="CosyVoice-300M-SFT", response_format="pcm"),
                   timeout=60, stream=True) as response:
        response.raise_for_status()
        assert response.headers["X-DeskDive-PCM"] == "stream-v1"
        parts = []
        for data in response.iter_content(chunk_size=None):
            if not parts:
                first = monotonic() - start
            assert data and len(data) % 2 == 0
            parts.append(data)
            if cancel:
                break
        total = monotonic() - start
        audio = b"".join(parts)
        print(f"first={first:.2f}s total={total:.2f}s audio={len(audio)/48000:.2f}s "
              f"chunks={len(parts)} cancelled={cancel}", flush=True)
        return audio, len(parts)


if __name__ == "__main__":
    text = ("画面中有三个图形。左侧是红色圆形，中间是蓝色方块，"
            "右侧是绿色的三角形。它们按照从左到右的顺序排列。")
    data, chunks = measure(text)
    assert chunks > 1
    print(recognize(data), flush=True)
    measure(text, cancel=True)
    data, _ = measure("新的数字是417。")
    answer = recognize(data)
    print(answer)
    assert "417" in answer and "图形" not in answer
