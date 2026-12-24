"""Modelo auxiliar REAL de la Parte B. Solo para demostraciones con ilustraciones sintéticas.
No es CLIP ni un sustituto automático; el despliegue debe seleccionarlo expresamente.
"""
import base64
from hashlib import sha256
from io import BytesIO
from pathlib import Path
import sys

HERE=Path(__file__).resolve().parent
ROOT=HERE.parent
MODEL="smartcampus/vision-auxiliar-logreg"
VERSION="smartcampus-auxiliar-logreg-v1"

def file_sha(path):
    return sha256(path.read_bytes()).hexdigest()

def revision():
    paths=[ROOT/'investigacion/dataset/casos.csv',ROOT/'investigacion/evaluar_experimento.py',Path(__file__)]
    return sha256(':'.join(file_sha(p) for p in paths).encode()).hexdigest()

class AuxVision:
    def __init__(self):
        import numpy as np
        import sklearn
        from sklearn.linear_model import LogisticRegression
        from sklearn.pipeline import make_pipeline
        from sklearn.preprocessing import StandardScaler
        sys.path.insert(0,str(ROOT/'investigacion'))
        from evaluar_experimento import features, normalize
        import csv
        self.features=features; self.normalize=normalize
        self.device="cpu"; self.sklearn_version=sklearn.__version__
        self.model_id=MODEL;self.version=VERSION;self.revision=revision()
        data=ROOT/'investigacion/dataset'
        with (data/'casos.csv').open(encoding='utf-8-sig') as f:
            train=[r for r in csv.DictReader(f,delimiter=';') if r['particion']=='entrenamiento']
        if len(train)!=210 or len({r['id'] for r in train})!=210:
            raise ValueError("Entrenamiento auxiliar incompleto")
        for r in train:
            p=(data/r['imagen']).resolve()
            if not p.is_relative_to(data.resolve()) or file_sha(p)!=r['sha256']:
                raise ValueError("Huella de entrenamiento incorrecta")
        X=np.array([features(data/r['imagen']) for r in train])
        self.models={}
        for task,target in [('sub','subcategoria'),('nivel','prioridad')]:
            model=make_pipeline(StandardScaler(),LogisticRegression(C=.1,max_iter=600,random_state=20261218))
            model.fit(X,[r[target] for r in train])
            self.models[task]=model

    def analyze(self,encoded):
        from servidor import decode_image, LABEL_HASH
        # Usa el mismo validador que CLIP y las mismas características de B.
        _,digest=decode_image(encoded)
        features=self.features(BytesIO(base64.b64decode(encoded,validate=True))).reshape(1,-1)
        scores={task:dict(zip(model.classes_,model.predict_proba(features)[0].tolist()))
                for task,model in self.models.items()}
        return {"version":self.version,"model":self.model_id,"revision":self.revision,
                "label_sha256":LABEL_HASH,"image_sha256":digest,"sklearn":self.sklearn_version,
                "device":self.device,"scores":self.normalize(scores),"enfoque":"auxiliar_sintetico"}
