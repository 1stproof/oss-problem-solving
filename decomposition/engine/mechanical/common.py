"""Mechanical pipeline shared paths. No model calls anywhere in this module."""
import gzip, hashlib, importlib.util, json, os, sys, tempfile
from pathlib import Path
sys.dont_write_bytecode = True
import sys; sys.path.insert(0, str(Path(__file__).resolve().parent.parent)); import paths  # engine/paths.py: data roots
CODE = Path(__file__).resolve().parent
RUN3M = CODE.parent                                        # decomposition/engine
R5 = RUN3M / 'pipeline-v2'                          # mechanical parser (document.prepare; loaded explicitly by decompose.py)
R7X = RUN3M / 'round7/extraction'                          # graph, packets
FARM = paths.DATA_ROOT
SOURCES = FARM / 'sources'                   # raw arXiv source trees (downloaded mechanically)
CURRENT_INDEX = FARM / 'documents-index.json'   # model-built documents (comparison only)
CURRENT_DEPS = FARM / 'extraction-deps'             # packets built on the model-built documents
DATA = FARM / 'mechanical'


def load(p):
    p = Path(p)
    return json.loads(gzip.decompress(p.read_bytes()) if p.suffix == '.gz' else p.read_text())


def save(p, x):
    p = Path(p); p.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(prefix='.' + p.name, dir=p.parent)
    with os.fdopen(fd, 'w', errors='surrogateescape') as f:
        f.write(x if isinstance(x, str) else json.dumps(x, indent=1, ensure_ascii=True) + '\n')
    os.replace(tmp, p)


def gzsave(p, x):
    p = Path(p); p.parent.mkdir(parents=True, exist_ok=True)
    with gzip.GzipFile(filename=str(p), mode='wb', compresslevel=3, mtime=0) as out:
        out.write((json.dumps(x, ensure_ascii=True, separators=(',', ':')) + '\n').encode())


def module(name, p):
    s = importlib.util.spec_from_file_location(name, p); m = importlib.util.module_from_spec(s); sys.modules[name] = m; s.loader.exec_module(m); return m


def papers():
    """The 52 current papers and versions (the comparison set)."""
    return [(e['paper'], e['version'], e['document_path']) for e in load(CURRENT_INDEX)['documents']]
