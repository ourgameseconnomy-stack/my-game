import asyncio, json, secrets, string, os, re
from aiohttp import web
from pathlib import Path
rooms={}
def code():
 while True:
  c=''.join(secrets.choice(string.digits) for _ in range(6))
  if c not in rooms:return c
async def broadcast(room,msg,skip=None):
 for ws in list(room):
  if ws is not skip and not ws.closed: await ws.send_json(msg)
async def socket(request):
 ws=web.WebSocketResponse(max_msg_size=4096,heartbeat=20);await ws.prepare(request)
 room=None; key=None; state=None
 try:
  async for msg in ws:
   if msg.type!=web.WSMsgType.TEXT:continue
   try: d=json.loads(msg.data)
   except ValueError:continue
   if not isinstance(d,dict):continue
   if d.get('type') in ('create','join') and room is None:
    key=code() if d['type']=='create' else str(d.get('code',''))
    if d['type']=='create': rooms[key]={}
    if not re.fullmatch(r'\d{6}',key):await ws.send_json({'type':'error','message':'Nieprawidłowy kod.'});continue
    if key not in rooms:await ws.send_json({'type':'error','message':'Nie znaleziono pokoju.'});continue
    if len(rooms[key])>=3:await ws.send_json({'type':'error','message':'Pokój jest pełny (3 graczy).'});continue
    room=rooms[key]; room[ws]=None
    await ws.send_json({'type':'welcome','code':key,'slot':len(room),'players':[s for s in room.values() if s]})
   elif d.get('type')=='state' and room is not None:
    try:
     x,y=float(d['x']),float(d['y']); direction=int(d['d'])
     if not all(abs(v)<100000 for v in (x,y)) or direction not in range(4):continue
    except (ValueError,TypeError,KeyError):continue
    state={'id':id(ws),'x':x,'y':y,'d':direction,'mov':bool(d.get('mov')),'area':str(d.get('area',''))[:100],'name':str(d.get('name','Wędrowiec'))[:14],'pal':{k:v for k,v in (d.get('pal') or {}).items() if k in ('shirt','pants','hair','cloak','beard') and (v is None or isinstance(v,str) and len(v)<30)}}
    room[ws]=state;await broadcast(room,{'type':'state','player':state},ws)
 finally:
  if room is not None:
   room.pop(ws,None)
   if state:await broadcast(room,{'type':'left','id':state['id']})
   if not room:rooms.pop(key,None)
 return ws
async def index(request):return web.FileResponse(Path(__file__).with_name('4.1-multiplayer.html'))
app=web.Application();app.router.add_get('/',index);app.router.add_get('/ws',socket)
if __name__=='__main__':web.run_app(app,host='0.0.0.0',port=int(os.environ.get('PORT','18765')))
