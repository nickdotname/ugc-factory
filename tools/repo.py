"""The kit is a branch of ugc-factory. Songs, voice code and recordings are on other branches of the same repository, so this one clone reaches them all. It never changes your files or your branch."""
import os,subprocess,sys,time
from paths import ROOT
U=os.environ.get('UGC') or ROOT; GIT=['git','-C',U,'-c','fetch.negotiationAlgorithm=noop','-c','gc.auto=0','-c','maintenance.auto=false']
def git(*a,input=None,env=None):
    for i in range(3):                       # two fetches at the same moment can trip over each other, so a failed one gets another go
        r=subprocess.run(GIT+list(a),input=input,capture_output=True,env=dict(os.environ,**(env or {})))
        if not r.returncode or a[0]!='fetch': break
        time.sleep(3)
    if r.returncode: sys.exit('git '+' '.join(a[:3])+' failed: '+r.stderr.decode()[-600:])
    return r.stdout
if 'ugc-factory' not in subprocess.run(['git','-C',U,'remote','get-url','origin'],capture_output=True,text=True).stdout: sys.exit('This has to run in the kit as cloned from nickdotname/ugc-factory (README.md has the command), or with UGC=/path/to/a/clone of it.')
def fetch(branch):
    """the newest commit of a branch, without downloading its files until they are asked for"""
    git('fetch','-q','--depth','1','--no-tags','--filter=blob:none','origin',f'+refs/heads/{branch}:refs/kit/{branch}'); return git('rev-parse',f'refs/kit/{branch}').decode().strip()
def read(commit,path): return git('cat-file','blob',f'{commit}:{path}')
def names(commit,path=None): return git('ls-tree','-r','--name-only',commit,*([path] if path else [])).decode().split('\n')[:-1]
