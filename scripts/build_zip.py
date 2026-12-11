"""Create a clean handoff archive without environments, caches or repository metadata."""
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT/'dist'/'TransitScope_Group3_Submission.zip'
DIRS = ['mobility','web','tests','docs','scripts','data/raw','data/source/mbta','data/source/mbta_week','data/weekly/raw','.github','artifacts']
FILES = ['README.md','TEAMMATE_GUIDE.md','requirements.txt','requirements-data.txt','requirements-ui.txt','.gitignore','.gitattributes','LICENSE','start_windows.bat']


def main():
    OUTPUT.parent.mkdir(exist_ok=True)
    selected=[ROOT/name for name in FILES]
    for folder in DIRS:
        selected.extend(p for p in (ROOT/folder).rglob('*') if p.is_file() and '__pycache__' not in p.parts and p.suffix not in ('.pyc','.log'))
    # Include current reference outputs for inspection; commands can regenerate them.
    for folder in ['data/weekly/cleaned','data/weekly/curated']:
        selected.extend(p for p in (ROOT/folder).rglob('*') if p.is_file() and 'calls.parquet' not in p.parts)
    with ZipFile(OUTPUT,'w',ZIP_DEFLATED,compresslevel=9) as archive:
        for path in sorted(set(selected)):
            archive.write(path,'TransitScope/'+str(path.relative_to(ROOT)))
    with ZipFile(OUTPUT) as archive:
        assert archive.testzip() is None
        print(f'{OUTPUT}\n{len(archive.namelist())} files; {OUTPUT.stat().st_size/1024/1024:.2f} MB')


if __name__=='__main__':
    main()
