"""Confirm a resolved operator command before addressing a locally owned SITL."""
import asyncio
import json
import secrets
import subprocess
import time

from dashboard.control import ControlError
from dashboard.data import ROOT, read
from .parser import resolve


def context(control):
    process = control.process
    return control.maze, control.model, process.pid if process and process.poll() is None else None


async def preview(control, text):
    try:
        result = await asyncio.to_thread(resolve, text)
    except (RuntimeError, OSError, ValueError, subprocess.SubprocessError) as exc:
        raise ControlError(f'Komut çözümleyicisi: {exc}') from exc
    command = result['action']
    token = secrets.token_urlsafe(24) if command else None
    control.operator_preview = (token, command, time.monotonic()+60, context(control)) if token else None
    return dict(text=text, token=token, **result)


async def recognize():
    def capture():
        command = ['/mnt/c/ProjeX/BinaryLED-AI/.venv-voice/Scripts/python.exe','-X','utf8',
                   'C:/ProjeX/MazeDroneAI/integrations/turkish_commands/listen_windows.py']
        result = subprocess.run(command, capture_output=True, text=True, encoding='utf-8', timeout=24, check=True)
        return json.loads(result.stdout)
    try:
        result = await asyncio.to_thread(capture)
    except (OSError, ValueError, subprocess.SubprocessError) as exc:
        raise ControlError(f'Realtek/Vosk kullanılamadı: {exc}') from exc
    if result.get('error'):
        raise ControlError(result['error'])
    words = result.get('result',[])
    text = result.get('text','')
    reliable = (bool(words) and '[unk]' not in text.split() and not result.get('needs_review')
                and min(w.get('conf',0) for w in words)>=.85)
    return dict(text=text, reliable=reliable, grammar_active=result.get('grammar_active',False),
                grammar_excluded_words=result.get('grammar_excluded_words',[]))


async def confirm(control, token):
    pending = getattr(control,'operator_preview',None)
    control.operator_preview = None
    if not pending or not secrets.compare_digest(pending[0],token):
        raise ControlError('Geçerli bir komut önizlemesi gerekli.')
    _, action, expiry, previous = pending
    if time.monotonic()>expiry or previous != context(control):
        raise ControlError('Görev durumu değişti. Komutu yeniden çözümleyin.')
    timeout = 1800 if control.maze.startswith('hard') else 1200 if control.maze.startswith('medium') else 900
    running = context(control)[2] is not None
    if action=='takeoff' or (action=='solve' and not running):
        await control.start_ardupilot(timeout,hold=action=='takeoff')
        return 'Güvenli kalkış istendi; hover sonrasında komut beklenecek.' if action=='takeoff' else 'ArduPilot labirent görevi istendi.'
    if not running or control.autopilot!='ardupilot' or control.operator_file is None:
        raise ControlError('Panelin başlattığı aktif ArduPilot görevi gerekli.')
    if action in ('stop','land'):
        await control.stop()
        return 'Kontrollü duruş ve güvenli iniş istendi.'
    live = read(ROOT/'logs/ardupilot-live.json',{})
    if not live.get('armed') or not live.get('telemetry_fresh') or time.time()-live.get('written_at',0)>2:
        raise ControlError('Güncel armed telemetrisi bulunamadı.')
    state = live.get('state')
    if action=='hold' and state in ('OBSERVING','THINKING','EXECUTING','OPERATOR_HOLD'):
        value, message = 'hold', 'Bekleme istendi. Mevcut güvenli manevra tamamlanınca havada bekleyecek.'
    elif action in ('resume','solve') and state=='OPERATOR_HOLD':
        value, message = 'run', 'Labirent görevine devam istendi.'
    else:
        raise ControlError('Komut mevcut uçuş durumunda kullanılamaz.')
    tmp = control.operator_file.with_suffix('.tmp')
    tmp.write_text(value)
    tmp.replace(control.operator_file)
    return message
