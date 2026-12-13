"""Local API contracts; fake controller only here, never in the dashboard runtime."""
import asyncio
import ast
from pathlib import Path
from unittest.mock import patch
import pytest
pytest.importorskip('fastapi')
from fastapi.testclient import TestClient
from dashboard.app import app
from dashboard.data import ROOT,experiments,geometry,detail,comparison
from dashboard.control import Controller,ControlError

class MonitorStub:
    def get(self,maze):return dict(gazebo_connected=False,lidar_connected=False,pose=None,scan=None)
class ControlStub:
    def __init__(self,*args):self.lock=asyncio.Lock();self.active=False;self.calls=[]
    def busy(self):return self.active
    async def select(self,maze,model):
        if self.active:raise ControlError('busy')
        self.calls.append((maze,model))
    async def snapshot(self):return dict(connections=dict(gazebo=False,px4=False,lidar=False),live={})
    async def start_mission(self,*args):
        if self.active:raise ControlError('busy')
        self.active=True
    async def start_sim(self):self.calls.append('simulation')
    async def bridge(self):pass
    async def stop(self):self.calls.append('controlled-landing');self.active=False
    async def close_sim(self):
        if self.active:raise ControlError('busy')
        self.calls.append('close')
    async def reset(self):
        if self.active:raise ControlError('busy')
        self.calls.append('reset')

@pytest.fixture
def client():
    with patch('dashboard.app.Monitor',MonitorStub),patch('dashboard.app.Controller',ControlStub):
        with TestClient(app) as c:yield c
HEAD={'X-MazeDrone-Local':'1'}

def test_offline_is_not_zero_or_live(client):
    s=client.get('/api/state').json()
    assert not any(s['connections'].values()) and s['live']=={}
def test_cross_origin_control_blocked(client):
    assert client.post('/api/control/start-mission').status_code==403
    assert client.post('/api/control/start-mission',headers={**HEAD,'Origin':'https://external.invalid'}).status_code==403
def test_geometry_cannot_be_injected_into_mission(client):
    assert client.post('/api/control/start-mission',headers=HEAD,json={'walls':[],'goal':[4,4]}).status_code==422
    assert client.post('/api/selection',headers=HEAD,json={'maze':'easy','model':'gemma','route':[]}).status_code==422
def test_duplicate_and_selection_guard(client):
    assert client.post('/api/control/start-mission',headers=HEAD,json={}).status_code==200
    assert client.post('/api/control/start-mission',headers=HEAD,json={}).status_code==409
    assert client.post('/api/selection',headers=HEAD,json={'maze':'hard','model':'gemma'}).status_code==409
    assert client.post('/api/control/close-simulation',headers=HEAD).status_code==409
    assert client.post('/api/control/reset',headers=HEAD).status_code==409
    assert client.post('/api/control/safe-stop',headers=HEAD).status_code==200
    assert app.state.control.calls[-1]=='controlled-landing'
@pytest.mark.parametrize('action',['land','safe-stop'])
def test_stop_contract_uses_same_safe_landing(client,action):
    client.post('/api/control/start-mission',headers=HEAD)
    client.post('/api/control/'+action,headers=HEAD)
    assert 'controlled-landing' in app.state.control.calls
def test_history_filters_and_raw_exports(client):
    allrows=client.get('/api/history').json()
    assert sum(r['phase']=='phase3' for r in allrows)==34
    row=allrows[0]
    filtered=client.get('/api/history',params={'source':row['source_id'],'maze':row['maze'],'model':row['model_mode']}).json()
    assert filtered and all(r['source_id']==row['source_id'] and r['maze']==row['maze'] for r in filtered)
    grouped=client.get('/api/history',params={'group':row['group_id']}).json()
    assert grouped and all(r['group_id']==row['group_id'] for r in grouped)
    assert any(g['group_id']==row['group_id'] for g in client.get('/api/history-groups').json())
    for fmt in ('csv','jsonl'):
        response=client.get(f"/api/export/{row['phase']}/{row['mission_id']}/{fmt}")
        assert response.status_code==200 and len(response.content)>10
    assert client.get('/api/experiment/phase4/unknown').status_code==404
def test_replay_label_and_geometry_boundary():
    row=experiments()[0];record=detail(row['phase'],row['mission_id'])
    assert record['source']=='RECORDED_EXPERIMENT_NOT_LIVE'
    assert geometry('hard')['source']=='VISUALIZATION_ONLY_NOT_NAVIGATION'
    for folder in ('src/phase4','src/navigation','src/memory'):
        for path in (ROOT/folder).glob('*.py'):
            tree=ast.parse(path.read_text(encoding='utf-8'))
            for node in ast.walk(tree):
                if isinstance(node,ast.ImportFrom):assert not (node.module or '').startswith('dashboard')
                if isinstance(node,ast.Import):assert all(not n.name.startswith('dashboard') for n in node.names)
def test_comparison_never_merges_sources():
    for row in comparison()['groups']:
        members=[r for r in experiments() if r['group_id']==row['group_id'] and r['model_mode']==row['model'] and r['maze']==row['maze'] and r['mode']=='navigate']
        assert len(members)==row['n'] and len({r['source_id'] for r in members})==1
def test_real_controller_rejects_repeated_busy_start():
    c=Controller(MonitorStub());c.launching=True
    with pytest.raises(ControlError):asyncio.run(c.start_mission())
    with pytest.raises(ControlError):asyncio.run(c.select('hard','gemma'))
