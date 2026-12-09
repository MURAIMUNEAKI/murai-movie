"""Repository entry point; implementation also travels with the standalone skill."""
import runpy
from pathlib import Path
implementation=Path(__file__).resolve().parents[1]/'skills/murai-character-video/scripts/youtube_upload.py'
if __name__=='__main__':
    runpy.run_path(str(implementation),run_name='__main__')
else:
    globals().update(runpy.run_path(str(implementation)))
