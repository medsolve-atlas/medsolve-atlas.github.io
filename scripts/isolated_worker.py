"""Linux-only, closed syscall allowlist for the built-in numeric evaluators.

The parent supplies bounded JSON on stdin. No submitted Python or Lean is evaluated.
"""
import ctypes
import errno
import json
import os
import resource
import socket
import sys
from pathlib import Path

sys.path.insert(0,str(Path(__file__).resolve().parent))
from verify import MAX_FILE, matrix_certificate, dual_jsr_interval, paired_binary, locus_marker_audit, finite_erasure_cover

def confine():
    for key,limit in ((resource.RLIMIT_AS,256*1024**2),(resource.RLIMIT_CPU,8),(resource.RLIMIT_FSIZE,0),(resource.RLIMIT_CORE,0),(resource.RLIMIT_NOFILE,4),(resource.RLIMIT_NPROC,0)):
        resource.setrlimit(key,(limit,limit))
    libc=ctypes.CDLL(None,use_errno=True)
    if libc.prctl(38,1,0,0,0) != 0:  # PR_SET_NO_NEW_PRIVS
        raise RuntimeError('cannot prohibit privilege elevation')
    lib=ctypes.CDLL('libseccomp.so.2',use_errno=True)
    lib.seccomp_init.argtypes=[ctypes.c_uint32]
    lib.seccomp_init.restype=ctypes.c_void_p
    lib.seccomp_syscall_resolve_name.argtypes=[ctypes.c_char_p]
    lib.seccomp_syscall_resolve_name.restype=ctypes.c_int
    lib.seccomp_rule_add.argtypes=[ctypes.c_void_p,ctypes.c_uint32,ctypes.c_int,ctypes.c_uint]
    lib.seccomp_load.argtypes=[ctypes.c_void_p]
    lib.seccomp_release.argtypes=[ctypes.c_void_p]
    deny=0x00050000 | errno.EPERM
    allow=0x7fff0000
    ctx=lib.seccomp_init(deny)
    if not ctx:
        raise RuntimeError('cannot initialize isolation')
    try:
        # No path opens, sockets, exec, clone, mount, ptrace, ioctl, or filesystem writes.
        names='read write close fstat lseek brk mmap munmap mremap mprotect madvise clock_gettime gettimeofday getpid gettid futex rt_sigreturn rt_sigprocmask rt_sigaction sigaltstack getrandom exit exit_group'
        for name in names.split():
            number=lib.seccomp_syscall_resolve_name(name.encode())
            if number>=0 and lib.seccomp_rule_add(ctx,allow,number,0)!=0:
                raise RuntimeError('isolation rule failed')
        if lib.seccomp_load(ctx)!=0:
            raise RuntimeError('isolation unavailable')
    finally:
        lib.seccomp_release(ctx)

def main():
    confine()
    if sys.argv[1:]==['--self-test']:
        # Harmless probes of the worker boundary; no network address is contacted.
        checks={}
        for name,action in [('open',lambda:os.open('/dev/null',os.O_RDONLY)),('socket',socket.socket)]:
            try:
                action()
            except PermissionError:
                checks[name]='denied'
            else:
                raise RuntimeError('expected denial for '+name)
        sys.stdout.write(json.dumps(checks)+'\n')
        return
    raw=sys.stdin.buffer.read(2*MAX_FILE+1)
    if len(raw)>2*MAX_FILE:
        raise ValueError('input exceeds worker limit')
    request=json.loads(raw)
    funcs={'weighted_contraction':matrix_certificate,'dual_jsr_interval':dual_jsr_interval,'paired_binary':paired_binary,'locus_marker_audit':locus_marker_audit,'finite_erasure_cover':finite_erasure_cover}
    result=funcs[request['method']](request['protocol'],request['evidence'])
    sys.stdout.write(json.dumps(result)+'\n')

if __name__=='__main__':
    try:
        main()
    except Exception as exc:
        sys.stderr.write('isolated check rejected: '+str(exc)[:300]+'\n')
        sys.exit(1)
