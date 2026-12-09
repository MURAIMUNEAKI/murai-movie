"""Upload only selected local videos to the channel verified by the caller.

OAuth credentials, tokens, session URLs, channel IDs and checkpoints stay local.
No service account, developer channel, remote media download or TLS bypass.
The requests transport handles HTTP 308 as resumable progress, never a redirect.
"""
from __future__ import annotations
import argparse
import contextlib
import hashlib
import json
import os
import re
import sys
import time
from pathlib import Path
from urllib.parse import urlencode, urlparse

API='https://www.googleapis.com/youtube/v3/'
UPLOAD='https://www.googleapis.com/upload/youtube/v3/'
READ='https://www.googleapis.com/auth/youtube.readonly'
WRITE='https://www.googleapis.com/auth/youtube.upload'
CAPTIONS='https://www.googleapis.com/auth/youtube.force-ssl'
CHUNK=8*1024*1024
TRANSIENT={429,500,502,503,504}

class UploadError(RuntimeError): pass

def load_json(path):
    return json.loads(Path(path).read_text(encoding='utf-8-sig'))

def save_json(path,value):
    path=Path(path);path.parent.mkdir(parents=True,exist_ok=True)
    tmp=path.with_name(path.name+'.tmp')
    tmp.write_text(json.dumps(value,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    with contextlib.suppress(OSError): os.chmod(tmp,0o600)
    os.replace(tmp,path)

def checksum(path):
    h=hashlib.sha256()
    with Path(path).open('rb') as f:
        for chunk in iter(lambda:f.read(CHUNK),b''):h.update(chunk)
    return h.hexdigest()

def validate_manifest(path,keys=None,with_captions=False):
    path=Path(path).resolve();data=load_json(path)
    if not isinstance(data,dict) or not isinstance(data.get('videos'),list) or not data['videos']:
        raise UploadError('Manifest must contain a non-empty videos array.')
    entries=[];seen=set()
    allowed={'key','video','thumbnail','captions','title','titleFile','description','descriptionFile','tags','tagsFile','categoryId','language','captionName','madeForKids','containsSyntheticMedia'}
    for original in data['videos']:
        if not isinstance(original,dict) or set(original)-allowed:raise UploadError('Unknown manifest field; privacy is set by CLI only.')
        item=dict(original);key=item.get('key','')
        # Burned-in video captions remain untouched. Additional YouTube tracks
        # are opt-in even when a manifest contains an optional SRT path.
        if not with_captions:item.pop('captions',None)
        if not isinstance(key,str) or not re.fullmatch(r'[A-Za-z0-9_-]{1,100}',key) or key in seen:raise UploadError('Each key must be unique and use letters, digits, _ or -.')
        seen.add(key)
        if keys and key not in keys:continue
        for field in ['video','thumbnail','captions']:
            if field in item:
                item[field]=str((path.parent/str(item[field])).resolve())
                p=Path(item[field])
                if not p.is_file() or p.stat().st_size==0:raise UploadError(f'{key}: missing/empty {field}.')
        if 'video' not in item:raise UploadError(f'{key}: video is required.')
        if Path(item['video']).suffix.lower()!='.mp4':raise UploadError(f'{key}: this starter uploader accepts MP4 videos.')
        for field in ['title','description','tags']:
            if field+'File' in item:
                if field in item:raise UploadError(f'{key}: use {field} OR {field}File.')
                raw=(path.parent/item[field+'File']).read_text(encoding='utf-8-sig').strip()
                item[field]=json.loads(raw) if field=='tags' else raw
            item.pop(field+'File',None)
        title=item.get('title','');description=item.get('description','');tags=item.get('tags',[])
        if not isinstance(title,str) or not 1<=len(title)<=100 or any(c in title for c in '<>'):raise UploadError(f'{key}: title must contain 1–100 characters, without < or >.')
        if not isinstance(description,str) or len(description)>5000:raise UploadError(f'{key}: description exceeds 5000 characters.')
        if not isinstance(tags,list) or any(not isinstance(t,str) or not t for t in tags) or sum(len(t)+1 for t in tags)>480:raise UploadError(f'{key}: tags must be a short string array (up to 480 combined characters).')
        for field in ['madeForKids','containsSyntheticMedia']:
            if field in item and not isinstance(item[field],bool):raise UploadError(f'{key}: {field} must be a boolean.')
        if 'madeForKids' not in item:raise UploadError(f'{key}: explicitly set madeForKids true or false.')
        if not str(item.get('categoryId','27')).isdigit():raise UploadError(f'{key}: invalid categoryId.')
        if 'thumbnail' in item:
            thumb=Path(item['thumbnail'])
            if thumb.suffix.lower() not in {'.png','.jpg','.jpeg'} or thumb.stat().st_size>=2*1024*1024:raise UploadError(f'{key}: thumbnail must be PNG/JPEG below 2 MiB.')
        if 'captions' in item and Path(item['captions']).suffix.lower()!='.srt':raise UploadError(f'{key}: this helper accepts SRT captions.')
        item['description']=description;item['tags']=tags
        entries.append(item)
    if keys and set(keys)-seen:raise UploadError('Requested key does not exist in manifest.')
    if not entries:raise UploadError('No videos selected.')
    return entries

def make_body(item,privacy='private'):
    if privacy not in {'private','unlisted','public'}:raise UploadError('Invalid privacy.')
    status={'privacyStatus':privacy,'selfDeclaredMadeForKids':item['madeForKids']}
    if 'containsSyntheticMedia' in item:status['containsSyntheticMedia']=item['containsSyntheticMedia']
    return {'snippet':{'title':item['title'],'description':item['description'],'tags':item['tags'],'categoryId':str(item.get('categoryId','27')),'defaultLanguage':item.get('language','ja')},'status':status}

def assert_channel(channels,expected):
    if not expected:raise UploadError('--expected-channel-id is required before any upload.')
    if len(channels)!=1 or channels[0].get('id')!=expected:raise UploadError('Channel mismatch: nothing was uploaded. Sign in to the correct channel and retry.')
    return channels[0]

def api_json(response,accepted=(200,201)):
    if response.status_code not in accepted:
        # Do not echo URLs, bearer tokens, OAuth responses or resumable sessions.
        raise UploadError(f'YouTube API returned HTTP {response.status_code}; inspect quota/permissions and retry safely.')
    return response.json()

def authenticate(local,reauthorize=False,with_captions=False):
    # Install OS certificate-store support before requests/google-auth imports.
    # TLS remains verified; no local personal certificate is distributed.
    import truststore
    truststore.inject_into_ssl()
    from google.oauth2.credentials import Credentials
    from google_auth_oauthlib.flow import InstalledAppFlow
    from google.auth.transport.requests import AuthorizedSession,Request
    local=Path(local);token=local/'token.json';client=local/'client_secrets.json'
    scopes=[READ,WRITE]+([CAPTIONS] if with_captions else [])
    credentials=None
    if token.exists() and not reauthorize:
        credentials=Credentials.from_authorized_user_file(str(token))
        if not credentials.has_scopes(scopes):raise UploadError('Token lacks required scopes. Rerun channels --with-captions --reauthorize after reviewing permissions.')
        if credentials.expired and credentials.refresh_token:credentials.refresh(Request())
    if credentials is None or not credentials.valid:
        if not client.is_file():raise UploadError('Place your own Desktop OAuth client file at .local/client_secrets.json (or --local-dir).')
        if 'installed' not in load_json(client):raise UploadError('Use an OAuth Desktop app client, not a service account or Web client.')
        flow=InstalledAppFlow.from_client_secrets_file(str(client),scopes=scopes)
        credentials=flow.run_local_server(host='localhost',port=0,open_browser=True,authorization_prompt_message='Open this Google sign-in page: {url}',success_message='Authorization complete. You can close this window.',access_type='offline',prompt='consent select_account')
    save_json(token,json.loads(credentials.to_json()))
    return AuthorizedSession(credentials)

def own_channels(session):
    data=api_json(session.get(API+'channels',params={'part':'id,snippet','mine':'true'},timeout=60))
    items=data.get('items',[])
    for item in items:print(f"Channel: {item['snippet']['title']} / {item['id']}")
    if not items:raise UploadError('No YouTube channel was returned for this account.')
    return items

def fingerprint(item,privacy):
    clean={k:v for k,v in item.items() if k not in {'video','thumbnail','captions'}}
    clean['privacy']=privacy
    for key in ['video','thumbnail','captions']:
        if key in item:clean[key+'Sha256']=checksum(item[key])
    return hashlib.sha256(json.dumps(clean,sort_keys=True,ensure_ascii=False).encode()).hexdigest()

@contextlib.contextmanager
def state_lock(path):
    lock=Path(str(path)+'.lock');lock.parent.mkdir(parents=True,exist_ok=True)
    try:fd=os.open(lock,os.O_CREAT|os.O_EXCL|os.O_WRONLY,0o600)
    except FileExistsError:raise UploadError('Checkpoint is locked. Do not run two uploaders. After confirming no process remains, remove the .lock file.')
    try:
        os.write(fd,str(os.getpid()).encode());os.close(fd);yield
    finally:
        with contextlib.suppress(FileNotFoundError):lock.unlink()

def trusted_session_url(url):
    parsed=urlparse(url)
    if parsed.scheme!='https' or parsed.hostname not in {'www.googleapis.com','youtube.googleapis.com','upload.youtube.com'}:raise UploadError('Refusing unexpected resumable upload destination.')
    return url

def progress_response(response,total):
    if response.status_code in (200,201):
        data=response.json()
        if not data.get('id'):raise UploadError('Upload completed without a video ID; stop and inspect locally before retrying.')
        return total,data['id']
    if response.status_code==308:
        # Resumable Incomplete is progress, not a redirect. Requests never follows it.
        value=response.headers.get('Range','')
        if not value:return 0,None
        match=re.fullmatch(r'bytes=0-(\d+)',value)
        if not match:raise UploadError('Unexpected resumable Range header.')
        offset=int(match[1])+1
        if offset>total:raise UploadError('Server upload offset exceeds local file.')
        return offset,None
    if response.status_code in (404,410):raise UploadError('Resumable session expired. Do not delete checkpoint or reupload automatically; first check Studio for an existing video.')
    api_json(response)
    raise UploadError('Unexpected resumable response.')

def resumable_video(session,item,record,persist,privacy):
    total=Path(item['video']).stat().st_size
    if not record.get('sessionUrl'):
        result=session.post(UPLOAD+'videos',params={'uploadType':'resumable','part':'snippet,status','notifySubscribers':'false'},json=make_body(item,privacy),headers={'X-Upload-Content-Length':str(total),'X-Upload-Content-Type':'video/mp4'},timeout=60,allow_redirects=False)
        if result.status_code not in (200,201):api_json(result)
        uri=result.headers.get('Location')
        if not uri:raise UploadError('No resumable session returned.')
        record.update(sessionUrl=trusted_session_url(uri),offset=0);persist()
    uri=trusted_session_url(record['sessionUrl'])
    def probe():return session.put(uri,data=b'',headers={'Content-Length':'0','Content-Range':f'bytes */{total}'},timeout=120,allow_redirects=False)
    # Always ask the server on restart. Local offsets alone do not prove acceptance.
    response=probe();offset,video_id=progress_response(response,total)
    if video_id:
        record.update(videoId=video_id,offset=offset);record.pop('sessionUrl',None);persist()
    failures=0
    with Path(item['video']).open('rb') as file:
        while not video_id:
            if offset>=total:raise UploadError('All bytes accepted but completion is unconfirmed. Keep checkpoint and retry later.')
            file.seek(offset);chunk=file.read(min(CHUNK,total-offset));end=offset+len(chunk)-1
            try:
                response=session.put(uri,data=chunk,headers={'Content-Type':'video/mp4','Content-Length':str(len(chunk)),'Content-Range':f'bytes {offset}-{end}/{total}'},timeout=180,allow_redirects=False)
                if response.status_code in TRANSIENT:raise OSError('temporary server response')
            except (OSError,TimeoutError) as exc:
                failures+=1
                if failures>5:raise UploadError('Upload interrupted; checkpoint saved. Retry the same command.') from exc
                time.sleep(min(2**failures,30));response=probe()
            new_offset,video_id=progress_response(response,total)
            if new_offset==offset and not video_id:
                failures+=1
                if failures>5:raise UploadError('Upload made no progress; checkpoint saved.')
            else:failures=0
            offset=new_offset;record['offset']=offset
            if video_id:record['videoId']=video_id;record.pop('sessionUrl',None)
            persist()
            print(f"{item['key']}: {offset}/{total} bytes")
    return video_id

def attach_assets(session,item,record,persist):
    video_id=record['videoId']
    if item.get('thumbnail') and not record.get('thumbnailDone'):
        mime='image/png' if Path(item['thumbnail']).suffix.lower()=='.png' else 'image/jpeg'
        with Path(item['thumbnail']).open('rb') as f:
            api_json(session.post(UPLOAD+'thumbnails/set',params={'videoId':video_id,'uploadType':'media'},data=f,headers={'Content-Type':mime},timeout=120))
        record['thumbnailDone']=True;persist()
    if item.get('captions') and not record.get('captionsDone'):
        language=item.get('language','ja');name=item.get('captionName','日本語')
        tracks=api_json(session.get(API+'captions',params={'part':'snippet','videoId':video_id},timeout=60)).get('items',[])
        matches=[x for x in tracks if x.get('snippet',{}).get('language')==language and x.get('snippet',{}).get('name','')==name]
        if len(matches)>1:raise UploadError('Several matching caption tracks exist. Resolve in Studio before retrying.')
        if matches:caption_id=matches[0]['id']
        else:
            if record.get('captionPending'):raise UploadError('Previous caption insertion is uncertain. Keep checkpoint and check Studio; no automatic duplicate insertion.')
            boundary='murai_movie_caption_boundary'
            metadata=json.dumps({'snippet':{'videoId':video_id,'language':language,'name':name,'isDraft':False}},ensure_ascii=False).encode()
            payload=b'--'+boundary.encode()+b'\r\nContent-Type: application/json; charset=UTF-8\r\n\r\n'+metadata+b'\r\n--'+boundary.encode()+b'\r\nContent-Type: application/octet-stream\r\n\r\n'+Path(item['captions']).read_bytes()+b'\r\n--'+boundary.encode()+b'--\r\n'
            record['captionPending']=True;persist()
            response=session.post(UPLOAD+'captions',params={'part':'snippet','uploadType':'multipart'},data=payload,headers={'Content-Type':f'multipart/related; boundary={boundary}'},timeout=120)
            if response.status_code not in (200,201):record.pop('captionPending',None);persist()
            caption_id=api_json(response)['id']
        record.update(captionsDone=True,captionId=caption_id);record.pop('captionPending',None);persist()

def upload_entries(session,items,expected,state_path,privacy='private',allow_public=False,with_captions=False):
    if privacy=='public' and not allow_public:raise UploadError('Public upload requires --privacy public AND --allow-public.')
    channel=assert_channel(own_channels(session),expected)  # before starting upload sessions
    state_path=Path(state_path)
    with state_lock(state_path):
        state=load_json(state_path) if state_path.exists() else {'version':1,'channelId':channel['id'],'videos':{}}
        if state.get('version')!=1 or state.get('channelId')!=expected:raise UploadError('Checkpoint belongs to another channel or format; refusing upload.')
        def persist():save_json(state_path,state)
        for item in items:
            item=dict(item)
            if not with_captions:item.pop('captions',None)
            key=item['key'];digest=fingerprint(item,privacy);record=state['videos'].get(key)
            if record and record.get('fingerprint')!=digest:raise UploadError(f'{key}: inputs/privacy changed after checkpoint. Do not bypass duplicate protection; inspect Studio first.')
            if record is None:record={'fingerprint':digest,'privacy':privacy};state['videos'][key]=record;persist()
            if record.get('complete'):
                print(f'{key}: already completed; skipped.');continue
            if not record.get('videoId'):resumable_video(session,item,record,persist,privacy)
            # Verify ownership and privacy even when resuming a completed media upload.
            result=api_json(session.get(API+'videos',params={'part':'snippet,status','id':record['videoId']},timeout=60)).get('items',[])
            if len(result)!=1 or result[0]['snippet']['channelId']!=expected:raise UploadError('Uploaded video ownership could not be verified.')
            if result[0]['status']['privacyStatus']!=privacy:raise UploadError('YouTube privacy differs from requested setting. Check API restrictions or Studio; no automatic republishing.')
            attach_assets(session,item,record,persist)
            record['complete']=True;persist();print(f"{key}: done https://youtu.be/{record['videoId']} ({privacy})")

def parser():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('command',choices=['validate','channels','upload'])
    p.add_argument('--manifest',type=Path)
    p.add_argument('--local-dir',type=Path,default=Path('.local'))
    p.add_argument('--expected-channel-id')
    p.add_argument('--keys',nargs='+')
    p.add_argument('--privacy',choices=['private','unlisted','public'],default='private')
    p.add_argument('--allow-public',action='store_true')
    p.add_argument('--with-captions',action='store_true',help='Opt in to additional YouTube caption tracks and their required OAuth scope.')
    p.add_argument('--reauthorize',action='store_true',help='Explicitly sign in again after reviewing Google permissions.')
    return p

def main(argv=None):
    p=parser();args=p.parse_args(argv)
    if args.command in {'validate','upload'}:
        if not args.manifest:p.error('--manifest is required')
        items=validate_manifest(args.manifest,args.keys,args.with_captions)
    else:items=[]
    if args.command=='validate':print(f'Validated {len(items)} local video(s). No network request or upload.');return 0
    if args.command=='upload' and not args.expected_channel_id:p.error('--expected-channel-id is required')
    if args.privacy=='public' and not args.allow_public:p.error('--privacy public requires --allow-public')
    session=authenticate(args.local_dir,args.reauthorize,args.with_captions)
    if args.command=='channels':own_channels(session)
    else:upload_entries(session,items,args.expected_channel_id,args.local_dir/'upload-state.json',args.privacy,args.allow_public,args.with_captions)
    return 0

if __name__=='__main__':
    try:raise SystemExit(main())
    except UploadError as exc:print(f'ERROR: {exc}',file=sys.stderr);raise SystemExit(2)
    except KeyboardInterrupt:print('Interrupted. Keep .local checkpoint and rerun the same command.',file=sys.stderr);raise SystemExit(130)
    except Exception as exc:
        print(f'ERROR: {type(exc).__name__}. Local checkpoint retained; no authentication/session details printed.',file=sys.stderr)
        raise SystemExit(2)
