"""Copy the self-contained starter into a new or empty folder, without overwriting work."""
import argparse,json,shutil
from pathlib import Path
def main():
 parser=argparse.ArgumentParser(description=__doc__)
 parser.add_argument('--target',required=True,type=Path)
 parser.add_argument('--title',default='指定資料の解説')
 parser.add_argument('--source-url',default='')
 parser.add_argument('--style',choices=['colorful','classic'],default='colorful')
 parser.add_argument('--short',action='store_true',help='Vertical 9:16 short, about 40 seconds')
 args=parser.parse_args();target=args.target.expanduser().resolve()
 if target==Path(target.anchor) or (target.exists() and (not target.is_dir() or any(target.iterdir()))):
  parser.error('Target must be a new or empty directory; existing files are never overwritten.')
 if args.short and args.style!="colorful":parser.error("--short requires colorful")
 template=Path(__file__).resolve().parents[1]/'assets/template'
 shutil.copytree(template,target,dirs_exist_ok=True)
 if args.style=='colorful':
  shutil.copytree(template.parent/'colorful',target,dirs_exist_ok=True)
 config=json.loads((target/'config.json').read_text(encoding='utf-8'))
 if args.short:
  shutil.copytree(template.parent/'short',target,dirs_exist_ok=True)
  config.update(format='vertical-short',width=1080,height=1920,targetSeconds=40,cover=[args.title,'要点','40秒解説','何が変わる？'])
 config.update(title=args.title,sourceUrl=args.source_url)
 (target/'config.json').write_text(json.dumps(config,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
 (target/'out').mkdir(exist_ok=True)
 print(f'Created: {target}')
 print('Edit script.json/config.json; generate narration, timeline and envelope; then render.')
if __name__=='__main__':main()
