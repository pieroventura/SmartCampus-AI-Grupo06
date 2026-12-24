"""Servicio local de visión: CLIP zero-shot. No usa respuestas prefabricadas."""
import argparse
import base64
import binascii
from hashlib import sha256
import hmac
from http.server import BaseHTTPRequestHandler, HTTPServer
from io import BytesIO
import json
import os
from pathlib import Path
import sys
import warnings

from PIL import Image, ImageOps, UnidentifiedImageError

MODEL = "openai/clip-vit-base-patch32"
VERSION = "smartcampus-clip-zeroshot-v1"
REVISION = "3d74acf9a28c67741b2f4f2ea7635f0aaf6f0268"
LABEL_FILE = Path(__file__).with_name("etiquetas.json")
LABEL_BYTES = LABEL_FILE.read_bytes()
LABELS = json.loads(LABEL_BYTES)
LABEL_HASH = sha256(LABEL_BYTES).hexdigest()
MAX_IMAGE = 4 * 1024 * 1024
MAX_BODY = 6 * 1024 * 1024
Image.MAX_IMAGE_PIXELS = 24_000_000


def decode_image(data):
    """Valida tamaño, formato y dimensiones antes de la inferencia."""
    if not isinstance(data, str) or len(data) > MAX_BODY:
        raise ValueError("Imagen no válida")
    try:
        raw = base64.b64decode(data, validate=True)
    except (ValueError, binascii.Error) as exc:
        raise ValueError("Base64 no válido") from exc
    if not raw or len(raw) > MAX_IMAGE:
        raise ValueError("Imagen supera el tamaño permitido")
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("error", Image.DecompressionBombWarning)
            with Image.open(BytesIO(raw)) as im:
                if im.format not in ("JPEG", "PNG") or im.width * im.height > 24_000_000:
                    raise ValueError("Formato o dimensiones no permitidos")
                im.load()
                return ImageOps.exif_transpose(im).convert("RGB"), sha256(raw).hexdigest()
    except (UnidentifiedImageError, OSError, Image.DecompressionBombError,
            Image.DecompressionBombWarning) as exc:
        raise ValueError("No se pudo decodificar la fotografía") from exc


class ClipVision:
    def __init__(self, offline=False):
        import torch
        import transformers
        from transformers import CLIPModel, CLIPProcessor
        self.torch = torch
        self.transformers_version = transformers.__version__
        self.device = "cuda" if torch.cuda.is_available() else "cpu"
        # El snapshot queda en la caché local; offline evita conexiones posteriores.
        self.processor = CLIPProcessor.from_pretrained(MODEL, revision=REVISION, local_files_only=offline)
        self.model = CLIPModel.from_pretrained(
            MODEL, revision=REVISION, local_files_only=offline, use_safetensors=False, weights_only=True
        ).to(self.device).eval()
        self.revision = REVISION
        self.model_id = MODEL
        self.version = VERSION

    def predict(self, image):
        # Dos comparaciones independientes; los scores son relativos a candidatos.
        result = {}
        with self.torch.inference_mode():
            for task, mapping in LABELS.items():
                keys = list(mapping)
                prompts = [f"A photo of {mapping[k]}." for k in keys]
                tensors = self.processor(text=prompts, images=image, return_tensors="pt", padding=True)
                tensors = {key: value.to(self.device) for key, value in tensors.items()}
                scores = self.model(**tensors).logits_per_image.softmax(dim=-1)[0].cpu().tolist()
                result[task] = dict(zip(keys, scores))
        return result

    def analyze(self, encoded):
        image, digest = decode_image(encoded)
        return {
            "version": VERSION, "model": MODEL, "revision": self.revision,
            "label_sha256": LABEL_HASH, "image_sha256": digest,
            "transformers": self.transformers_version, "device": self.device,
            "scores": self.predict(image)
        }


class Handler(BaseHTTPRequestHandler):
    def log_message(self, fmt, *args):
        # No registra imágenes, títulos ni cabeceras de autenticación.
        print(f"Visión: {self.command} {self.path} {args[1] if len(args)>1 else ''}", flush=True)

    def reply(self, code, payload):
        data = json.dumps(payload, ensure_ascii=False, allow_nan=False).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        if self.path == "/salud":
            self.reply(200, {"ok": True, "model": self.server.vision.model_id, "version": self.server.vision.version})
        else:
            self.reply(404, {"error": "Ruta no encontrada"})

    def do_POST(self):
        if self.path != "/clasificar-imagen":
            return self.reply(404, {"error": "Ruta no encontrada"})
        secret = os.environ.get("SMARTCAMPUS_VISION_TOKEN", "")
        if secret and not hmac.compare_digest(self.headers.get("Authorization", ""), "Bearer " + secret):
            return self.reply(403, {"error": "No autorizado"})
        if self.headers.get_content_type() != "application/json":
            return self.reply(415, {"error": "Se requiere JSON"})
        try:
            size = int(self.headers.get("Content-Length", "0"))
            if not 0 < size <= MAX_BODY:
                return self.reply(413, {"error": "Tamaño no válido"})
            self.connection.settimeout(15)
            data = json.loads(self.rfile.read(size))
            if not isinstance(data, dict):
                raise ValueError("Objeto JSON requerido")
            result = self.server.vision.analyze(data.get("imagen_base64"))
            self.reply(200, result)
        except (ValueError, TypeError, TimeoutError):
            self.reply(422, {"error": "Fotografía o datos inválidos"})
        except (RuntimeError, OSError) as exc:
            print(f"Inferencia falló: {type(exc).__name__}", file=sys.stderr, flush=True)
            self.reply(503, {"error": "No se pudo ejecutar el modelo visual"})


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--modelo", choices=("clip","auxiliar"), default="clip", help="CLIP (predeterminado) o auxiliar sintético de B, sin sustitución automática")
    p.add_argument("--offline", action="store_true", help="Usar solo pesos guardados localmente")
    p.add_argument("--descargar", action="store_true", help="Preparar el modelo y salir")
    p.add_argument("--imagen", type=Path, help="Ejecutar diagnóstico real sobre una fotografía local y salir")
    args = p.parse_args()
    if args.modelo == "auxiliar":
        print("Cargando visión auxiliar sintética LogReg (no CLIP)...", flush=True)
        from auxiliar import AuxVision
        vision = AuxVision()
    else:
        print(f"Cargando {MODEL}...", flush=True)
        vision = ClipVision(offline=args.offline)
    if args.descargar:
        print("Modelo preparado correctamente.", flush=True)
        return
    if args.imagen:
        print(json.dumps(vision.analyze(base64.b64encode(args.imagen.read_bytes()).decode()), ensure_ascii=False, indent=2))
        return
    server = HTTPServer(("127.0.0.1", 8092), Handler)
    server.vision = vision
    print(f"Servicio visual listo: http://127.0.0.1:8092 ({vision.device})", flush=True)
    server.serve_forever()


if __name__ == "__main__":
    main()
