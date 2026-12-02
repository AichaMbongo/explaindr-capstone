"""Explicit loopback QA server: fresh synthetic database + fixed fictional engine.

Never imported by main.py or desktop packaging. No trained inference occurs here.
"""
from contextlib import asynccontextmanager, closing
from io import BytesIO
from pathlib import Path
import base64
import os
import tempfile
import sqlite3

from fastapi import FastAPI, Depends, Request
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from starlette.middleware.sessions import SessionMiddleware
from PIL import Image, ImageDraw
import database
import session_store
from access_control import active_user, clinician
from assessment_engine import engine
from routers import auth, patients, screening_sessions, assistant_demo, assistant

if os.getenv('EXPLAINDR_SYNTHETIC_UI') != '1':
    raise RuntimeError('This synthetic-only server requires EXPLAINDR_SYNTHETIC_UI=1.')

ROOT=Path(__file__).resolve().parents[1]
QA=ROOT/'docs'/'development'/'wireframe-ui-qa'
QA.mkdir(parents=True,exist_ok=True)
temp=tempfile.TemporaryDirectory(prefix='synthetic-',dir=QA)
database.DB_PATH=Path(temp.name)/'synthetic.db'
restore=os.getenv('EXPLAINDR_SYNTHETIC_RESTORE')
if restore:
    source=Path(restore).resolve()
    if source.parent!=QA.resolve() or not source.is_file():
        raise RuntimeError('Restore must name a synthetic QA snapshot in the QA directory.')
    with closing(sqlite3.connect(source.as_uri()+'?mode=ro',uri=True)) as previous:
        if previous.execute('SELECT username FROM users WHERE id=1').fetchone()!=('synthetic',):
            raise RuntimeError('Not a recognised synthetic demo database.')
        with closing(sqlite3.connect(database.DB_PATH)) as target:
            previous.backup(target)
else:
    database.init_db()
    with closing(database.get_connection()) as conn,conn:
        conn.execute("INSERT INTO users(id,username,password_hash,full_name,role,status) VALUES(1,'synthetic','not-a-login-password','Dr Demo Clinician','clinician','active')")
        for number,age,sex in ((1,56,'Female'),(2,62,'Male'),(3,48,'Female'),(4,71,'Male')):
            conn.execute('INSERT INTO patients(id,patient_id,name,age,sex) VALUES(?,?,?,?,?)',(number,f'SYN-{number:03}',f'Demo patient {number:03}',age,sex))
session_store.migrate(database.DB_PATH)
illustration=Image.new('RGB',(500,440),'#132030')
draw=ImageDraw.Draw(illustration)
draw.ellipse((85,40,415,370),fill='#824b31',outline='#b17b42',width=2)
draw.line([(90,180),(245,240),(400,100)],fill='#422f2a',width=5)
draw.line([(245,240),(130,335)],fill='#422f2a',width=4)
draw.text((35,402),'ILLUSTRATION ONLY - NO MODEL INFERENCE',fill='white')
buffer=BytesIO(); illustration.save(buffer,format='PNG')
SAMPLE=QA/'synthetic-retinal-illustration.png'
SAMPLE.write_bytes(buffer.getvalue())
URI='data:image/png;base64,'+base64.b64encode(buffer.getvalue()).decode()


def synthetic_engine():
    def predict(contents):
        return {'prediction':{'stage':2,'label':'Moderate diabetic retinopathy','description':'Fixed fictional demonstration value.'},
                'confidence_scores':[{'stage':i,'score':20} for i in range(5)],
                'images':{'preprocessed':URI,'heatmap_overlay':URI,'lime_overlay':URI},
                'metadata':{'model':'SYNTHETIC FIXTURE - not inference'}}
    return predict,{'version_label':'SYNTHETIC-NO-INFERENCE','model_name':'Synthetic fixture',
                    'checkpoint_hash':'NO-CHECKPOINT-SYNTHETIC-ONLY','preprocessing_version':'synthetic','label_mapping_version':'synthetic'}


@asynccontextmanager
async def lifespan(app):
    yield
    temp.cleanup()


app=FastAPI(title='ExplainDR synthetic UI verification',lifespan=lifespan)
app.add_middleware(SessionMiddleware,secret_key=os.urandom(48).hex())
app.dependency_overrides[engine]=synthetic_engine
app.state.synthetic_only = True


@app.get('/api/auth/session')
def current(user=Depends(active_user)):
    return {**user,'demo_mode':True}


@app.get('/')
def index(request:Request):
    # This shortcut exists only in this explicitly enabled synthetic QA process.
    # All subsequent API calls still traverse the signed-session role dependencies.
    if request.query_params.get('demo')=='workflow':
        request.session['user_id']=1
    return FileResponse(ROOT/'frontend'/'dist'/'index.html')


app.include_router(auth.router)
app.include_router(patients.router,dependencies=[Depends(clinician)])
app.include_router(screening_sessions.router)
app.include_router(assistant_demo.router)
app.include_router(assistant.router)
app.mount('/',StaticFiles(directory=ROOT/'frontend'/'dist',html=True),name='frontend')
