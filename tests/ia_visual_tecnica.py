"""Pruebas técnicas de Parte A; no son resultados de investigación ni pruebas del modelo."""
import base64
import csv
from hashlib import sha256
import importlib.util
from io import BytesIO
from pathlib import Path
import unittest
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
spec = importlib.util.spec_from_file_location("servidor_visual", ROOT / "ia_visual/servidor.py")
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)

class TestVisual(unittest.TestCase):
    def test_foto_jpeg_real_del_proyecto(self):
        raw = (ROOT / "public/assets/campus.jpg").read_bytes()
        image, digest = mod.decode_image(base64.b64encode(raw).decode())
        self.assertEqual(digest, sha256(raw).hexdigest())
        self.assertEqual(image.mode, "RGB")

    def test_png_valido(self):
        buf = BytesIO()
        Image.new("RGBA", (16,16), (1,2,3,255)).save(buf, "PNG")
        image, digest = mod.decode_image(base64.b64encode(buf.getvalue()).decode())
        self.assertEqual(image.size, (16,16))
        self.assertEqual(image.mode, "RGB")

    def test_rechaza_base64_invalido(self):
        with self.assertRaises(ValueError):
            mod.decode_image("???")
    def test_rechaza_archivo_no_imagen(self):
        with self.assertRaises(ValueError):
            mod.decode_image(base64.b64encode(b"un texto").decode())
    def test_rechaza_imagen_grande(self):
        with self.assertRaises(ValueError):
            mod.decode_image(base64.b64encode(b"a" * (mod.MAX_IMAGE + 1)).decode())
    def test_rechaza_gif(self):
        buf = BytesIO()
        Image.new("RGB", (8,8)).save(buf, "GIF")
        with self.assertRaises(ValueError):
            mod.decode_image(base64.b64encode(buf.getvalue()).decode())
    def test_catalogo_coincide_con_bayes(self):
        with (ROOT / "app/piloto.csv").open(encoding="utf-8") as f:
            sub = {row["subcategoria"] for row in csv.DictReader(f, delimiter=";")}
        self.assertEqual(set(mod.LABELS["sub"]), sub)
        self.assertEqual(set(mod.LABELS["nivel"]), {"alta", "media", "baja"})
    def test_hash_etiquetas(self):
        self.assertEqual(mod.LABEL_HASH, sha256((ROOT/"ia_visual/etiquetas.json").read_bytes()).hexdigest())

if __name__ == "__main__":
    unittest.main(verbosity=2)
