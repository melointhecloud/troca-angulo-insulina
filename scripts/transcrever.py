#!/usr/bin/env python3
"""Transcreve um vídeo/áudio de criativo para .txt (ElevenLabs Scribe, pt-BR).

Uso: python3 transcrever.py <video.mp4> [--saida DIR]
Precisa: ffmpeg e a variável ELEVENLABS_API_KEY.
Sem a chave: peça ao usuário o roteiro em .txt.
"""
import json
import os
import subprocess
import sys
import tempfile
import urllib.request
import uuid
from pathlib import Path


def main():
    if len(sys.argv) < 2:
        print(__doc__)
        sys.exit(2)
    video = Path(sys.argv[1])
    saida = Path(sys.argv[sys.argv.index("--saida") + 1]) if "--saida" in sys.argv else video.parent
    key = os.environ.get("ELEVENLABS_API_KEY")
    if not key:
        print("ERRO: ELEVENLABS_API_KEY não definida. Peça o roteiro em .txt ao usuário.")
        sys.exit(1)
    with tempfile.TemporaryDirectory() as tmp:
        mp3 = Path(tmp) / "a.mp3"
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(video), "-vn", "-ac", "1", "-ar", "16000", "-b:a", "48k", str(mp3)], check=True)
        bnd = uuid.uuid4().hex
        parts = []
        for k, v in [("model_id", "scribe_v1"), ("language_code", "por"), ("tag_audio_events", "false")]:
            parts.append(f'--{bnd}\r\nContent-Disposition: form-data; name="{k}"\r\n\r\n{v}\r\n'.encode())
        parts.append(f'--{bnd}\r\nContent-Disposition: form-data; name="file"; filename="a.mp3"\r\nContent-Type: audio/mpeg\r\n\r\n'.encode() + mp3.read_bytes() + b"\r\n")
        body = b"".join(parts) + f"--{bnd}--\r\n".encode()
        req = urllib.request.Request("https://api.elevenlabs.io/v1/speech-to-text", data=body, method="POST",
                                     headers={"xi-api-key": key, "Content-Type": f"multipart/form-data; boundary={bnd}"})
        with urllib.request.urlopen(req, timeout=600) as r:
            texto = json.load(r)["text"].strip()
    saida.mkdir(parents=True, exist_ok=True)
    out = saida / (video.stem.strip() + ".txt")
    out.write_text(texto + "\n", encoding="utf-8")
    print(out.resolve())


if __name__ == "__main__":
    main()
