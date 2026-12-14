"""Create a metadata snapshot next to the script. No project data is copied."""
from pathlib import Path
import os,json

root=Path('C:/Polyana')
out=Path(__file__).parent
rows=[]
def visit(folder):
    with os.scandir(folder) as entries:
        for entry in entries:
            path=Path(entry.path)
            key=path.relative_to(root).as_posix()
            if key.casefold() in {'harness/_keys','harness/_source'}:
                continue
            st=entry.stat(follow_symlinks=False)
            if st.st_file_attributes & 1024:
                raise RuntimeError('Check reparse point: '+key)
            if entry.is_dir(follow_symlinks=False):
                visit(path)
            else:
                rows.append([key,st.st_size,int(st.st_mtime),st.st_file_attributes])
if __name__=='__main__':
    visit(root)
    with (out/'snapshot.json').open('x',encoding='utf8') as f:
        json.dump(rows,f,ensure_ascii=False)
