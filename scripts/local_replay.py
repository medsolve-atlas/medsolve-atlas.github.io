#!/usr/bin/env python3
"""Opt-in local replay of a reviewed standalone artifact. Never called by the website, release builder, or verifier."""
import argparse
import hashlib
import json
import os
import platform
import pwd
import re
import selectors
import shutil
import signal
import stat
import subprocess
import sys
import tempfile
import time
import uuid
from pathlib import Path

MAX_SOURCE=256*1024
MAX_LOG=64*1024
LIMIT_MEMORY=384*1024*1024
ENTRY={'python':('/usr/bin/python3',['-I','-S','-B','-']),'lean':('/usr/local/bin/lean',['-j1','--stdin'])}
ALLOWED_CALLS=set('''read readv pread64 write writev close close_range fstat newfstatat statx lseek getdents64
openat faccessat faccessat2 access readlink readlinkat getcwd chdir stat lstat fstatfs statfs
mmap mremap munmap mprotect madvise brk arch_prctl set_tid_address set_robust_list rseq futex
futex_waitv sched_yield sched_getaffinity rt_sigaction rt_sigprocmask rt_sigreturn sigaltstack
clock_gettime gettimeofday time nanosleep clock_nanosleep getpid getppid gettid getuid geteuid getgid
getegid getgroups getrandom prlimit64 getrlimit fcntl dup dup2 dup3 pipe pipe2 poll ppoll select
pselect6 epoll_create1 epoll_ctl epoll_wait eventfd2 getrusage uname sysinfo execve exit exit_group'''.split())

class Refused(ValueError):
    pass

def need(ok,why):
    if not ok:
        raise Refused(why)

def verified_source(base, filename, expected):
    """Open one regular file through directory FDs. Never follow symlinks or process archives."""
    need(re.fullmatch('[0-9a-f]{64}',expected),'expected a lowercase SHA-256')
    f=Path(filename)
    need(not f.is_absolute() and f.parts and '..' not in f.parts,'use a path beneath the reviewed directory')
    flags=os.O_DIRECTORY|os.O_NOFOLLOW|os.O_RDONLY
    fd=os.open('/',flags)
    try:
        for part in Path(os.path.abspath(base)).parts[1:]+f.parts[:-1]:
            new=os.open(part,flags,dir_fd=fd)
            os.close(fd);fd=new
        source=os.open(f.parts[-1],os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK,dir_fd=fd)
        with os.fdopen(source,'rb') as stream:
            st=os.fstat(stream.fileno())
            need(stat.S_ISREG(st.st_mode) and 0<st.st_size<=MAX_SOURCE,'reviewed artifact must be a regular file <=256 KiB')
            data=stream.read(MAX_SOURCE+1)
    finally:
        os.close(fd)
    need(len(data)<=MAX_SOURCE and hashlib.sha256(data).hexdigest()==expected,'artifact hash mismatch')
    data.decode('utf-8')
    return data

def filter_profile():
    return {'defaultAction':'SCMP_ACT_ERRNO','defaultErrnoRet':1,'architectures':['SCMP_ARCH_X86_64'],
            'syscalls':[{'names':sorted(ALLOWED_CALLS),'action':'SCMP_ACT_ALLOW'},
                        {'names':['clone'],'action':'SCMP_ACT_ALLOW','args':[{'index':0,'value':0x7e030000,'valueTwo':0x10000,'op':'SCMP_CMP_MASKED_EQ'}]},
                        {'names':['clone3'],'action':'SCMP_ACT_ERRNO','errnoRet':38}]}

def bounded(cmd,env,data=b'',timeout=12,limit=MAX_LOG):
    """Bound combined stdout/stderr before retaining or displaying any untrusted output."""
    with tempfile.TemporaryFile() as source:
        source.write(data);source.seek(0)
        p=subprocess.Popen(cmd,env=env,stdin=source,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,
                           start_new_session=True,close_fds=True)
        try:
            out=bytearray();deadline=time.monotonic()+timeout
            with selectors.DefaultSelector() as sel:
                sel.register(p.stdout,selectors.EVENT_READ)
                while True:
                    left=deadline-time.monotonic()
                    need(left>0 and sel.select(left),'time limit reached')
                    chunk=os.read(p.stdout.fileno(),8192)
                    if not chunk:break
                    need(len(out)+len(chunk)<=limit,'output limit reached')
                    out.extend(chunk)
            p.wait(timeout=max(0.01,deadline-time.monotonic()))
            return p.returncode, bytes(out)
        finally:
            if p.poll() is None:
                try: os.killpg(p.pid,signal.SIGKILL)
                except ProcessLookupError: pass
            p.wait(timeout=3);p.stdout.close()

def engine(cmd,env,*args):
    status,out=bounded(cmd+list(args),env,timeout=15,limit=512*1024)
    need(status==0,'local Podman refused '+args[0]+'; check rootless setup and required flags')
    return out

def check_host(info):
    host=info['host']
    need(host['security']['rootless'] is True and host['cgroupVersion']=='v2','rootless Linux cgroup v2 required')
    need({'cpu','memory','pids'}<=set(host['cgroupControllers']),'delegated CPU, memory and PID controllers required')

def create_args(name,image,profile,hooks,mode):
    executable,args=ENTRY[mode]
    return ['create','--name',name,'--pull=never','--network=none','--ipc=none','--pid=private',
            '--uts=private','--userns=private','--cgroupns=private','--user=65534:65534','--cap-drop=ALL',
            '--security-opt=no-new-privileges','--security-opt=seccomp='+str(profile),'--hooks-dir='+str(hooks),
            '--read-only','--read-only-tmpfs=false','--tmpfs=/run:ro,nosuid,nodev,noexec,size=64k,notmpcopyup','--image-volume=ignore','--no-healthcheck','--systemd=false',
            '--http-proxy=false','--unsetenv-all','--no-hosts','--no-hostname','--dns=none','--passwd=false',
            '--log-driver=none','--cpus=0.5','--memory=384m','--memory-swap=384m','--pids-limit=32',
            '--ulimit=cpu=20:20','--ulimit=core=0:0','--ulimit=nofile=64:64','--timeout=35','--stop-timeout=0',
            '--workdir=/','--interactive','--entrypoint',executable,image,*args]

def audit(spec,mode,profile):
    """Inspect the final generated OCI spec after init and before any image process starts."""
    proc=spec['process']; linux=spec['linux']
    need(spec['root']['readonly'] is True and proc['noNewPrivileges'] is True,'read-only root and no-new-privileges required')
    need(proc['user']['uid']==65534 and proc['user']['gid']==65534 and not proc['user'].get('additionalGids'),'unexpected container identity')
    need(all(not v for v in proc['capabilities'].values()),'unexpected capabilities')
    need(proc.get('args')==[ENTRY[mode][0],*ENTRY[mode][1]],'unexpected entry point')
    need(set(proc.get('env',[]))<={'container=podman'},'unexpected inherited environment')
    need(not any(spec.get('hooks',{}).values()),'OCI hooks prohibited')
    need(proc.get('terminal',False) is False,'TTY prohibited')
    ns={n['type']:n for n in linux['namespaces']}
    for key in ['user','mount','pid','network','uts','cgroup']:
        need(key in ns,'missing namespace '+key)
    for ns_name,n in ns.items():
        if n.get('path'):
            # Rootless runtimes may pre-create a network or user namespace. It must differ from the host.
            need(ns_name in ('user','network'),'unexpected pre-existing namespace')
            own='/proc/self/ns/'+('net' if ns_name=='network' else 'user')
            need(os.path.isabs(n['path']) and not os.path.samefile(n['path'],own),'host namespace prohibited')
    res=linux['resources'];cpu=res['cpu'];mem=res['memory']
    need(0<cpu['quota'] and 0<cpu['period'] and cpu['quota']*2<=cpu['period'],'CPU quota missing')
    need(0<mem['limit']<=LIMIT_MEMORY and 0<=mem['swap']<=LIMIT_MEMORY and 0<res['pids']['limit']<=32,'memory/swap/pid limits missing')
    # The generated OCI specification is authoritative, including distribution-supplied default mounts.
    expected={'/proc':'proc','/dev':'tmpfs','/dev/pts':'devpts','/dev/shm':'tmpfs','/dev/mqueue':'mqueue','/sys':'sysfs','/sys/fs/cgroup':'cgroup','/run':'tmpfs'}
    for m in spec.get('mounts',[]):
        dest=m['destination'];typ=m['type'];opts=set(m.get('options',[]))
        need(dest in expected and typ==expected[dest] and not (opts & {'bind','rbind'}),'host or unexpected mount rejected: '+dest)
        if typ in ('sysfs','cgroup'):
            need('ro' in opts,'writable system mount')
    stddev={'/dev/null':(1,3),'/dev/zero':(1,5),'/dev/full':(1,7),'/dev/random':(1,8),
            '/dev/urandom':(1,9),'/dev/tty':(5,0),'/dev/ptmx':(5,2)}
    for device in linux.get('devices',[]):
        need(device['type']=='c' and stddev.get(device['path'])==(device['major'],device['minor']),'extra host devices prohibited')
    sec=linux['seccomp']
    need(sec['defaultAction']=='SCMP_ACT_ERRNO' and set(sec.get('architectures',[]))=={'SCMP_ARCH_X86_64'},'unexpected seccomp policy')
    # OCI engines may split grouped rules; compare normalized name/action/argument tuples.
    def norm(conf):
        return {(n,r['action'],tuple(sorted((a['index'],a['op'],a['value'],a.get('valueTwo',0)) for a in r.get('args',[])))) for r in conf['syscalls'] for n in r['names']}
    need(norm(sec)==norm(profile),'unexpected effective syscall policy')

def replay(mode,base,filename,expected,image,reviewed):
    need(reviewed,'explicit review acknowledgement required')
    need(sys.platform=='linux' and platform.machine()=='x86_64' and os.geteuid()!=0,'rootless x86-64 Linux required')
    need(re.fullmatch('sha256:[0-9a-f]{64}',image),'supply an immutable local image ID')
    need(Path(filename).suffix==('.py' if mode=='python' else '.lean'),'one standalone source file required')
    data=verified_source(base,filename,expected)
    binary=shutil.which('podman',path='/usr/bin:/bin');need(binary,'local Podman is not installed')
    uid=os.geteuid()
    env={'PATH':'/usr/sbin:/usr/bin:/sbin:/bin','HOME':pwd.getpwuid(uid).pw_dir,'XDG_RUNTIME_DIR':'/run/user/'+str(uid),'LC_ALL':'C'}
    cmd=[binary,'--remote=false']
    check_host(json.loads(engine(cmd,env,'info','--format','json')))
    inspect=json.loads(engine(cmd,env,'image','inspect',image))[0]
    found=inspect['Id'].removeprefix('sha256:')
    need(found==image[7:],'local image content ID mismatch')
    name='medsolve-local-'+uuid.uuid4().hex
    with tempfile.TemporaryDirectory() as temp:
        work=Path(temp);hooks=work/'hooks';hooks.mkdir()
        fp=work/'seccomp.json';profile=filter_profile();fp.write_text(json.dumps(profile))
        try:
            engine(cmd,env,*create_args(name,image,fp,hooks,mode))
            engine(cmd,env,'init',name)
            config=json.loads(engine(cmd,env,'container','inspect',name))[0]
            need(config['HostConfig']['NetworkMode']=='none' and not config['HostConfig']['Privileged'],'unexpected container settings')
            path=Path(config['OCIConfigPath'])
            need(path.is_absolute() and path.name=='config.json' and path.is_file() and path.stat().st_size<=1024*1024,'effective OCI spec unavailable')
            audit(json.loads(path.read_bytes()),mode,profile)
            status,log=bounded(cmd+['start','--attach','--interactive',name],env,data=data,timeout=40)
            return {'exit_code':status,'source_sha256':expected,'image_id':image,'engine':'local-rootless-podman','output':log.decode('utf-8','replace'),'scientific_status_change':False}
        finally:
            # A uniquely named container is removed even after a refusal, timeout or interrupted read.
            status,_=bounded(cmd+['rm','--force','--time','0','--ignore',name],env,timeout=10)
            need(status==0,'cleanup failed; remove the local container '+name)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--mode',choices=ENTRY,required=True);p.add_argument('--directory',required=True)
    p.add_argument('--file',required=True);p.add_argument('--sha256',required=True);p.add_argument('--image-id',required=True)
    p.add_argument('--reviewed',action='store_true',help='confirm that you personally reviewed the source and pinned local image')
    a=p.parse_args()
    result=replay(a.mode,a.directory,a.file,a.sha256,a.image_id,a.reviewed)
    print(json.dumps(result,ensure_ascii=True))
    return 0 if result['exit_code']==0 else 1

if __name__=='__main__':
    try:
        sys.exit(main())
    except (ValueError,KeyError,TypeError,UnicodeError,OSError,subprocess.SubprocessError) as e:
        sys.exit('replay refused: '+str(e))
