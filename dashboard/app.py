"""Local FastAPI + SSE + prebuilt React. No hosted services or navigation geometry channel."""
import asyncio
import csv
import io
import json
import os
import signal
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Literal
from fastapi import FastAPI,HTTPException,Request
from fastapi.responses import FileResponse,StreamingResponse,JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel,ConfigDict,Field
from dashboard.data import ROOT,experiments,geometry,detail,comparison,training,locate
from dashboard.control import Controller,ControlError
from dashboard.monitor import Monitor
from dashboard.resources import Resources
from src.mazes import MazeName
from integrations.turkish_commands import service as operator
from src.phase4.runtime import clean

@asynccontextmanager
async def lifespan(app):
    app.state.monitor=Monitor();app.state.control=Controller(app.state.monitor);app.state.resources=Resources()
    await app.state.control.bridge()
    yield
    if app.state.control.busy():
        await app.state.control.stop()
        for _ in range(180):
            if not app.state.control.busy():break
            await asyncio.sleep(.5)

app=FastAPI(title='MazeDrone AI',version='4.0.0',lifespan=lifespan)

class Selection(BaseModel):
    model_config=ConfigDict(extra='forbid')
    maze:MazeName='easy'
    model:Literal['gemma','tinystories','classical']='tinystories'
class MissionRequest(BaseModel):
    model_config=ConfigDict(extra='forbid')
    mode:Literal['navigate','takeoff-test']='navigate'
    timeout:int=Field(default=900,ge=60,le=1800)

class OperatorText(BaseModel):
    text:str=Field(min_length=1,max_length=120)

class OperatorApproval(BaseModel):
    token:str=Field(min_length=1,max_length=64)

def local_command(request):
    if request.headers.get('x-mazedrone-local')!='1':raise HTTPException(403,'Yerel kontrol başlığı gerekli.')
    origin=request.headers.get('origin')
    if origin and origin not in ('http://127.0.0.1:8765','http://localhost:8765'):raise HTTPException(403,'Yalnızca yerel panel kontrol edebilir.')

@app.exception_handler(ControlError)
async def control_error(request,exc):return JSONResponse(status_code=409,content=dict(detail=str(exc)))

@app.get('/api/health')
async def health():return dict(app='MazeDrone AI',version='4.0.0',busy=app.state.control.busy())
@app.get('/api/state')
async def state():return clean(await app.state.control.snapshot())
@app.get('/api/events')
async def events(request:Request):
    async def stream():
        while not await request.is_disconnected():
            yield 'data: '+json.dumps(clean(await app.state.control.snapshot()),ensure_ascii=False,allow_nan=False)+'\n\n'
            await asyncio.sleep(.5)
    return StreamingResponse(stream(),media_type='text/event-stream',headers={'Cache-Control':'no-cache','X-Accel-Buffering':'no'})
@app.get('/api/geometry/{maze}')
async def world(maze:MazeName):return geometry(maze)
@app.post('/api/selection')
async def selection(body:Selection,request:Request):
    local_command(request);await app.state.control.select(body.maze,body.model);return dict(ok=True)
@app.post('/api/operator/preview')
async def operator_preview(body:OperatorText,request:Request):
    local_command(request)
    return await operator.preview(app.state.control,body.text)
@app.post('/api/operator/listen')
async def operator_listen(request:Request):
    local_command(request)
    return await operator.recognize()
@app.post('/api/operator/confirm')
async def operator_confirm(body:OperatorApproval,request:Request):
    local_command(request)
    return dict(message=await operator.confirm(app.state.control,body.token))
@app.post('/api/control/{action}')
async def action(action:str,request:Request,body:MissionRequest=MissionRequest()):
    local_command(request);control=app.state.control
    if action=='start-simulation':
        async with control.lock:await control.start_sim()
    elif action=='start-mission':await control.start_mission(body.mode,body.timeout)
    elif action=='start-ardupilot':await control.start_ardupilot(body.timeout)
    elif action in ('safe-stop','land'):await control.stop()
    elif action=='close-simulation':
        async with control.lock:await control.close_sim()
    elif action=='reset':await control.reset()
    else:raise HTTPException(404,'Bilinmeyen kontrol komutu.')
    return dict(ok=True,action=action)
@app.get('/api/history')
async def history(model:str|None=None,maze:str|None=None,result:str|None=None,source:str|None=None,date:str|None=None,group:str|None=None):
    rows=experiments()
    return [r for r in rows if (not model or r['model_mode']==model) and (not maze or r['maze']==maze)
        and (not result or r['result']==result) and (not source or r['source_id']==source) and (not date or r['date_local']==date) and (not group or r['group_id']==group)]
@app.get('/api/history-groups')
async def history_groups():
    groups={}
    for row in experiments():
        key=row['group_id']
        if key not in groups:
            source=row['source_id'][:12] if not row['source_id'].startswith('unrecorded:') else row['mission_id'][:15]
            groups[key]=dict(group_id=key,label=f"{row['phase']} · {source} · {row['model_mode']} · {(row.get('checkpoint_sha256') or 'UNKNOWN')[:8]}")
    return list(groups.values())
@app.get('/api/experiment/{phase}/{mission_id}')
async def experiment(phase:str,mission_id:str):
    try:return clean(detail(phase,mission_id))
    except FileNotFoundError:raise HTTPException(404,'Deney bulunamadı.')
@app.get('/api/export/{phase}/{mission_id}/{format}')
async def export(phase:str,mission_id:str,format:Literal['csv','jsonl']):
    try:folder=locate(phase,mission_id)
    except FileNotFoundError:raise HTTPException(404,'Deney bulunamadı.')
    path=folder/('telemetry.csv' if format=='csv' else 'events.jsonl')
    return FileResponse(path,filename=f'{mission_id}.{format}')
@app.get('/api/comparison')
async def comparisons():return clean(comparison())
@app.get('/api/training')
async def trainings():return clean(training())
@app.get('/api/system')
async def system():return app.state.resources.snapshot()
@app.post('/api/shutdown')
async def shutdown(request:Request):
    local_command(request)
    if app.state.control.busy():raise ControlError('Önce güvenli iniş tamamlanmalı.')
    await app.state.control.close_sim()
    asyncio.get_running_loop().call_later(.3,lambda:os.kill(os.getpid(),signal.SIGTERM))
    return dict(ok=True)

DIST=ROOT/'dashboard/frontend/dist'
if (DIST/'assets').exists():app.mount('/assets',StaticFiles(directory=DIST/'assets'),name='assets')
@app.get('/{path:path}')
async def frontend(path:str):
    if path.startswith('api/'):raise HTTPException(404)
    if not (DIST/'index.html').exists():raise HTTPException(503,'Frontend derlenmemiş; npm run build çalıştırın.')
    return FileResponse(DIST/'index.html')
