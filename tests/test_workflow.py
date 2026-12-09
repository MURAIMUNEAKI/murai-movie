"""Offline smoke tests; no Google credentials or external mutations."""
import importlib.util,json,subprocess,sys,tempfile,unittest
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location('uploader',ROOT/'scripts/youtube_upload.py')
u=importlib.util.module_from_spec(spec);spec.loader.exec_module(u)

class Response:
    def __init__(self,status=200,data=None,headers=None):self.status_code=status;self.data=data or {};self.headers=headers or {}
    def json(self):return self.data

class FakeSession:
    def __init__(self):self.posts=[];self.puts=[];self.gets=[];self.channel='TEST_CHANNEL';self.privacy='private';self.uploaded=False
    def get(self,url,**kwargs):
        self.gets.append(url)
        if url.endswith('channels'):return Response(data={'items':[{'id':self.channel,'snippet':{'title':'Test channel'}}]})
        if url.endswith('videos'):return Response(data={'items':[{'id':'TEST_VIDEO','snippet':{'channelId':self.channel},'status':{'privacyStatus':self.privacy}}]})
        if url.endswith('captions'):return Response(data={'items':[]})
        raise AssertionError(url)
    def post(self,url,**kwargs):
        self.posts.append((url,kwargs))
        if url.endswith('videos'):return Response(headers={'Location':'https://www.googleapis.com/upload/test-session'})
        return Response(data={'id':'TEST_TRACK'})
    def put(self,url,**kwargs):
        self.puts.append((url,kwargs));assert kwargs['allow_redirects'] is False
        if kwargs['headers']['Content-Range'].startswith('bytes */'):
            return Response(data={'id':'TEST_VIDEO'}) if self.uploaded else Response(308)
        self.uploaded=True;return Response(data={'id':'TEST_VIDEO'})

class Workflow(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.root=Path(self.tmp.name)
        (self.root/'video.mp4').write_bytes(b'dummy video bytes for offline test only')
        self.item={'key':'lesson-01','video':str(self.root/'video.mp4'),'title':'テスト用','description':'','tags':[],'madeForKids':False}
    def tearDown(self):self.tmp.cleanup()
    def test_private_default(self):
        self.assertEqual(u.parser().parse_args(['upload']).privacy,'private')
        self.assertEqual(u.make_body(self.item)['status']['privacyStatus'],'private')
    def test_channel_mismatch_before_mutation(self):
        session=FakeSession()
        with self.assertRaises(u.UploadError):u.upload_entries(session,[self.item],'OTHER_CHANNEL',self.root/'state.json')
        self.assertEqual(session.posts,[]);self.assertEqual(session.puts,[])
    def test_public_requires_explicit_flag(self):
        session=FakeSession()
        with self.assertRaises(u.UploadError):u.upload_entries(session,[self.item],'TEST_CHANNEL',self.root/'state.json','public')
        self.assertEqual(session.posts,[])
    def test_upload_and_duplicate_skip(self):
        session=FakeSession();state=self.root/'state.json'
        u.upload_entries(session,[self.item],'TEST_CHANNEL',state)
        self.assertEqual(session.posts[0][1]['json']['status']['privacyStatus'],'private')
        count=len(session.posts);u.upload_entries(session,[self.item],'TEST_CHANNEL',state)
        self.assertEqual(len(session.posts),count)
        saved=u.load_json(state);self.assertTrue(saved['videos']['lesson-01']['complete'])
        self.assertNotIn('sessionUrl',saved['videos']['lesson-01'])
    def test_changed_input_is_not_reuploaded(self):
        session=FakeSession();state=self.root/'state.json'
        u.upload_entries(session,[self.item],'TEST_CHANNEL',state)
        self.item['title']='変更後'
        with self.assertRaises(u.UploadError):u.upload_entries(session,[self.item],'TEST_CHANNEL',state)
        self.assertEqual(len(session.posts),1)
    def test_resume_after_completion_before_checkpoint(self):
        session=FakeSession();session.uploaded=True
        record={'sessionUrl':'https://www.googleapis.com/upload/test-session','offset':0}
        saved=[]
        result=u.resumable_video(session,self.item,record,lambda:saved.append(dict(record)),'private')
        self.assertEqual(result,'TEST_VIDEO');self.assertEqual(record['videoId'],'TEST_VIDEO');self.assertEqual(len(session.posts),0)
    def test_http308_is_progress(self):
        self.assertEqual(u.progress_response(Response(308,headers={'Range':'bytes=0-262143'}),524288),(262144,None))
    def test_untrusted_session_rejected(self):
        with self.assertRaises(u.UploadError):u.trusted_session_url('https://example.invalid/session')
    def test_lock_prevents_two_writers(self):
        with u.state_lock(self.root/'state.json'):
            with self.assertRaises(u.UploadError):
                with u.state_lock(self.root/'state.json'):pass
    def test_manifest_and_hidden_public_rejected(self):
        manifest=self.root/'manifest.json';item=dict(self.item);item['video']='video.mp4'
        manifest.write_text(json.dumps({'videos':[item]}),encoding='utf-8')
        self.assertEqual(len(u.validate_manifest(manifest)),1)
        item['privacy']='public';manifest.write_text(json.dumps({'videos':[item]}),encoding='utf-8')
        with self.assertRaises(u.UploadError):u.validate_manifest(manifest)
    def test_additional_captions_default_off_even_in_manifest(self):
        manifest=self.root/'manifest.json';item=dict(self.item);item['video']='video.mp4';item['captions']='missing.srt'
        manifest.write_text(json.dumps({'videos':[item]}),encoding='utf-8')
        validated=u.validate_manifest(manifest)
        self.assertNotIn('captions',validated[0])
        with self.assertRaises(u.UploadError):u.validate_manifest(manifest,with_captions=True)
        session=FakeSession();item['captions']=str(self.root/'missing.srt');item['video']=str(self.root/'video.mp4')
        u.upload_entries(session,[item],'TEST_CHANNEL',self.root/'state.json')
        self.assertFalse(any(url.endswith('captions') for url in session.gets))
        self.assertFalse(any(url.endswith('captions') for url,_ in session.posts))
    def test_additional_captions_explicit_opt_in(self):
        srt=self.root/'video.srt';srt.write_text('1\n00:00:00,000 --> 00:00:01,000\nテスト\n',encoding='utf-8')
        item=dict(self.item,captions=str(srt));session=FakeSession()
        u.upload_entries(session,[item],'TEST_CHANNEL',self.root/'state.json',with_captions=True)
        self.assertEqual(sum(url.endswith('captions') for url,_ in session.posts),1)
    def test_uncertain_caption_result_does_not_insert_twice(self):
        srt=self.root/'video.srt';srt.write_text('dummy subtitle',encoding='utf-8')
        session=FakeSession();record={'videoId':'TEST_VIDEO','captionPending':True}
        with self.assertRaises(u.UploadError):u.attach_assets(session,dict(self.item,captions=str(srt)),record,lambda:None)
        self.assertFalse(any(url.endswith('captions') for url,_ in session.posts))
    def test_bootstrap_and_overwrite_refusal(self):
        starter=ROOT/'skills/murai-character-video/scripts/bootstrap.py';target=self.root/'new-project'
        cmd=[sys.executable,str(starter),'--target',str(target),'--title','テスト資料']
        first=subprocess.run(cmd,capture_output=True,text=True,encoding='utf-8')
        self.assertEqual(first.returncode,0,first.stderr)
        self.assertEqual(u.load_json(target/'config.json')['title'],'テスト資料')
        pngs=list((target/'public/character').rglob('*.png'));self.assertEqual(len(pngs),10)
        original=(target/'script.json').read_bytes()
        second=subprocess.run(cmd,capture_output=True,text=True,encoding='utf-8')
        self.assertNotEqual(second.returncode,0);self.assertEqual((target/'script.json').read_bytes(),original)

if __name__=='__main__':unittest.main()
