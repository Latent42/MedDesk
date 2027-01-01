# SPDX-License-Identifier: Apache-2.0
# CosyVoice model worker: Copyright (c) 2024 Alibaba Inc (authors: Xiang Lyu)
# MedDesk modifications and integration: Copyright (c) 2026 L.Henhessy
# and MedDesk contributors.
#
# Adapted from cosyvoice/cli/model.py at QwenAudio/CosyVoice revision
# 07e477519b8326c0469f2278ec89bad1de98bb8e. MedDesk adds interruptible
# SFT generation, failure handling, speech recognition and socket transport.
#
# Licensed under the Apache License, Version 2.0. You may obtain a copy at
# https://www.apache.org/licenses/LICENSE-2.0 or in ../../LICENSES/Apache-2.0.txt.
# Distributed on an "AS IS" basis, without warranties or conditions of any kind.
# See the License for the specific language governing permissions and limitations.
"""DeskDive speech endpoints. Model inference only, no desktop or chat routing."""
import io
import json
import os
import re
import select
import socket
import socketserver
import threading
import wave
from email import policy
from email.parser import BytesParser
from http.server import BaseHTTPRequestHandler
from pathlib import Path
from time import monotonic

import numpy as np
import sherpa_onnx
import torch
from cosyvoice.cli.model import CosyVoiceModel
from hyperpyyaml import load_hyperpyyaml
from scipy.signal import resample_poly
from whisper.tokenizer import get_tokenizer
from spoken import spoken_chinese


def clauses(text):
    # Prefer pauses, keep numbers and short sentences intact where possible.
    text = text[:240].strip()
    while text:
        limit = min(58, len(text))
        stop = next((i+1 for i,c in enumerate(text[:limit])
                     if c in "。！？；\n"), limit)
        if stop == limit and len(text) > limit:
            for i in range(limit, 9, -1):
                if text[i-1].isspace() or text[i-1] in "，、：,；":
                    stop = i
                    break
        yield text[:stop].strip()
        text = text[stop:].lstrip()


class InterruptibleCosyVoice(CosyVoiceModel):
    """Single SFT request under Speech.synthesis, including its token worker."""
    cancelled = staticmethod(lambda: False)
    failed = False

    def llm_job(self, text, prompt_text, llm_prompt_speech_token, llm_embedding, uuid):
        def length(t):
            return torch.tensor([t.shape[1]], dtype=torch.int32, device=self.device)
        try:
            with self.llm_context:
                tokens = self.llm.inference(
                    text=text.to(self.device), text_len=length(text),
                    prompt_text=prompt_text.to(self.device), prompt_text_len=length(prompt_text),
                    prompt_speech_token=llm_prompt_speech_token.to(self.device),
                    prompt_speech_token_len=length(llm_prompt_speech_token),
                    embedding=llm_embedding.to(self.device))
                for token in tokens:
                    if self.cancelled():
                        break
                    self.tts_speech_token_dict[uuid].append(token)
        except Exception as error:
            self.failed = True
            print("Token generation failed", type(error).__name__, flush=True)
        finally:
            self.llm_end_dict[uuid] = True

    def token2wav(self, *args, **kwargs):
        if self.cancelled() or self.failed:
            return torch.empty((1, 0))
        return super().token2wav(*args, **kwargs)


class Speech:
    def __init__(self):
        folder = next(Path("weights").glob("sherpa-onnx-sense-voice-*"))
        self.asr = sherpa_onnx.OfflineRecognizer.from_sense_voice(
            model=str(folder / "model.int8.onnx"), tokens=str(folder / "tokens.txt"),
            language="auto", use_itn=True, num_threads=3)
        self.tokenizer = get_tokenizer(multilingual=True, num_languages=100, language="en",
                                       task="transcribe")
        # Skip dataset processors and training-only dependencies.
        source = Path("weights/cosyvoice.yaml").read_text().split("# processor functions")[0]
        config = load_hyperpyyaml(io.StringIO(source))
        assert config["sample_rate"] == 22050
        self.model = InterruptibleCosyVoice(config["llm"], config["flow"], config["hift"], fp16=False)
        self.model.token_min_hop_len = 80
        self.model.stream_scale_factor = 2
        self.model.load("weights/llm.pt", "weights/flow.pt", "weights/hift.pt")
        self.speakers = torch.load("weights/spk2info.pt", map_location=self.model.device,
                                   weights_only=True)
        self.synthesis = threading.Lock()
        self.recognition = threading.Lock()

    def recognize(self, data):
        with wave.open(io.BytesIO(data)) as wav:
            if wav.getparams()[:3] != (1, 2, 16000):
                raise ValueError("Expected 16 kHz mono WAV")
            samples = np.frombuffer(wav.readframes(16000 * 60), dtype="<i2")
        if len(samples) < 1600 or not samples.any():
            return ""
        with self.recognition:
            stream = self.asr.create_stream()
            stream.accept_waveform(16000, samples.astype(np.float32) / 32768)
            self.asr.decode_stream(stream)
            text = re.sub(r"<\|[^|]*\|>", "", stream.result.text).strip()
            # Medical dictation homophone. Avoid changing "疾病造成..." or free text.
            return re.sub(r"病造(?=的?位置|区域|中心)", "病灶", text)

    @torch.inference_mode()
    def stream(self, text, voice, cancelled):
        # Native playback accepts at most 60 seconds. Keep the complete text in the HUD.
        text = re.sub(r"[*#_`]", "", text).strip()
        if not text or voice not in self.speakers:
            raise ValueError("Empty text or unknown speaker")
        if voice.startswith("中文"):
            text = spoken_chinese(text)
        embedding = self.speakers[voice]["embedding"]
        if not self.synthesis.acquire(timeout=12):
            raise TimeoutError()
        try:
            remaining = 59 * 24000
            self.model.cancelled = cancelled
            self.model.failed = False
            for clause in clauses(text):
                if not remaining or cancelled():
                    break
                ids = self.tokenizer.encode(clause.strip())
                tokens = torch.tensor([ids], dtype=torch.int32, device=self.model.device)
                # Short standalone replies need no internal overlap boundary.
                for result in self.model.tts(text=tokens, llm_embedding=embedding,
                                             flow_embedding=embedding, stream=len(text) > 20):
                    # Exhaust the current generator so CosyVoice frees its per-call caches.
                    if cancelled() or not remaining:
                        continue
                    samples = result["tts_speech"].flatten().float().numpy()
                    if not samples.size:
                        continue
                    out = resample_poly(samples, 160, 147)[:remaining]
                    if not np.isfinite(out).all():
                        raise RuntimeError("Invalid output")
                    remaining -= len(out)
                    yield (np.clip(out, -1, 1) * 32767).astype("<i2").tobytes()
                if self.model.failed:
                    raise RuntimeError("Speech generation failed")
        finally:
            self.model.cancelled = lambda: False
            self.synthesis.release()


class Handler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def send_speech(self, payload, start):
        self.close_connection = True
        disconnected = False
        def cancelled():
            nonlocal disconnected
            if not disconnected and select.select([self.connection], [], [], 0)[0]:
                try:
                    disconnected = not self.connection.recv(1, socket.MSG_PEEK)
                except OSError:
                    disconnected = True
            return disconnected
        size = 0
        first = None
        for pcm in speech.stream(payload["input"], payload.get("voice", "中文女"), cancelled):
            try:
                if first is None:
                    first = round(monotonic()-start, 2)
                    self.send_response(200)
                    self.send_header("Content-Type", "audio/pcm;rate=24000;channels=1;format=s16le")
                    self.send_header("X-DeskDive-PCM", "stream-v1")
                    self.send_header("Transfer-Encoding", "chunked")
                    self.send_header("Connection", "close")
                    self.end_headers()
                    self.pcm_started = True
                self.wfile.write(f"{len(pcm):x}\r\n".encode() + pcm + b"\r\n")
                size += len(pcm)
            except OSError:
                disconnected = True
        if not cancelled():
            if first is None:
                raise ValueError("No audio")
            self.wfile.write(b"0\r\n\r\n")
        print("TTS", first, round(monotonic()-start, 2), size, "cancel" if disconnected else "done", flush=True)

    def send_error(self, code, message=None, explain=None):
        # Once a PCM body has started, close the incomplete stream on failure.
        if not getattr(self, "pcm_started", False):
            super().send_error(code, message, explain)
        self.close_connection = True

    def log_message(self, *args):
        pass

    def reply(self, data, kind="application/json", status=200):
        self.send_response(status)
        self.send_header("Content-Type", kind)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        if self.path == "/health":
            self.reply(b'{"asr":"SenseVoiceSmall","tts":"CosyVoice-300M-SFT"}')
        elif self.path == "/v1/models":
            self.reply(json.dumps({"object": "list", "data": [
                {"id": name, "object": "model", "owned_by": "local"}
                for name in ("SenseVoiceSmall", "CosyVoice-300M-SFT")
            ]}).encode())
        else:
            self.send_error(404)

    def do_POST(self):
        start = monotonic()
        self.connection.settimeout(12)
        try:
            n = int(self.headers.get("Content-Length", "0"))
            if not 0 < n <= 2_100_000:
                return self.send_error(413)
            data = self.rfile.read(n)
            if self.path == "/v1/audio/transcriptions":
                header = self.headers["Content-Type"]
                if not header.startswith("multipart/form-data"):
                    return self.send_error(415)
                msg = BytesParser(policy=policy.default).parsebytes(
                    f"Content-Type: {header}\r\n\r\n".encode() + data)
                fields = {part.get_param("name", header="content-disposition"):
                          part.get_payload(decode=True) for part in msg.iter_parts()}
                text = speech.recognize(fields["file"])
                self.reply(json.dumps({"text": text}).encode())
                print("ASR", round(monotonic()-start, 2), flush=True)
            elif self.path == "/v1/audio/speech":
                payload = json.loads(data)
                self.send_speech(payload, start)
            else:
                self.send_error(404)
        except (BrokenPipeError, ConnectionResetError):
            pass
        except (ValueError, KeyError, AttributeError, TypeError, wave.Error, EOFError):
            self.send_error(400)
        except TimeoutError:
            self.send_error(503)
        except Exception as error:
            print("Inference failed", type(error).__name__, flush=True)
            self.send_error(500)


if __name__ == "__main__":
    os.umask(0o077)
    torch.set_float32_matmul_precision("high")
    speech = Speech()
    list(speech.stream("语音测试，正在检查分段播报。", "中文女", lambda: False))
    path = Path("speech.sock")
    if path.is_socket():
        path.unlink()
    with socketserver.ThreadingUnixStreamServer(str(path), Handler) as server:
        print("Ready", flush=True)
        server.serve_forever()
