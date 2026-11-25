"""Install Clang's matching public resource headers for Windows bindgen."""
from pathlib import Path, PurePosixPath
import shutil
import tarfile
import urllib.request
root=Path(__file__).resolve().parents[1]/'.tools/native'
target=root/'clang-resource/include'
archive=root/'clang-18.1.1.src.tar.xz'
if not (target/'stddef.h').exists():
    if not archive.exists():
        urllib.request.urlretrieve('https://github.com/llvm/llvm-project/releases/download/llvmorg-18.1.1/clang-18.1.1.src.tar.xz',archive)
    with tarfile.open(archive,'r:xz') as source:
        for member in source:
            parts=PurePosixPath(member.name).parts
            if not member.isfile() or len(parts)<4 or parts[1:3]!=('lib','Headers') or '..' in parts:continue
            path=target.joinpath(*parts[3:]);path.parent.mkdir(parents=True,exist_ok=True)
            with source.extractfile(member) as stream,path.open('wb') as out:shutil.copyfileobj(stream,out)
            if member.name.endswith('LICENSE.TXT'):shutil.copy2(path,target.parent/'LICENSE.TXT')
    if not (target/'stddef.h').is_file():raise RuntimeError('Clang headers missing from source archive')
print('Clang resource headers ready')
