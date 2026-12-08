"""Defensive preflight tests; never execute an unreviewed external artifact."""
import copy
import hashlib
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPTS=Path(__file__).resolve().parents[1]/'scripts'
sys.path.insert(0,str(SCRIPTS))
import local_replay as r

class LocalReplayTest(unittest.TestCase):
    def setUp(self):
        self.profile=r.filter_profile()
        self.spec={'root':{'readonly':True},'process':{'user':{'uid':65534,'gid':65534},'args':['/usr/bin/python3','-I','-S','-B','-'],'capabilities':{'effective':[]},'noNewPrivileges':True,'env':[]},'mounts':[{'destination':'/dev','type':'tmpfs','options':['nosuid']}],'linux':{'namespaces':[{'type':t} for t in ['user','mount','pid','network','uts','cgroup']],'resources':{'cpu':{'quota':50000,'period':100000},'memory':{'limit':r.LIMIT_MEMORY,'swap':r.LIMIT_MEMORY},'pids':{'limit':32}},'seccomp':self.profile}}
    def test_attested_fixed_defaults(self):
        r.audit(self.spec,'python',self.profile)
        args=r.create_args('test','sha256:'+'0'*64,'/tmp/fixture.json','/tmp/empty','lean')
        for flag in ('--network=none','--pull=never','--unsetenv-all','--image-volume=ignore','--read-only','--no-healthcheck','--log-driver=none','--cap-drop=ALL','--pids-limit=32'):
            self.assertIn(flag,args)
        allowed={name for rule in self.profile['syscalls'] if rule['action']=='SCMP_ACT_ALLOW' for name in rule['names']}
        self.assertTrue({'socket','socketpair','connect','mount','unshare','ptrace','io_uring_setup'}.isdisjoint(allowed))
    def test_reject_overrides(self):
        for change in ('host-mount','env','capability','limits','privs','device','socket','hooks','namespace','entrypoint'):
            with self.subTest(change):
                s=copy.deepcopy(self.spec)
                if change=='host-mount': s['mounts'].append({'destination':'/mnt','type':'bind','options':['ro']})
                if change=='env': s['process']['env']=['EXAMPLE=fixture']
                if change=='capability': s['process']['capabilities']['effective']=['CAP_SYS_ADMIN']
                if change=='limits': s['linux']['resources']['memory']['limit']=0
                if change=='privs': s['process']['noNewPrivileges']=False
                if change=='device': s['linux']['devices']=[{'path':'/dev/example','type':'b','major':0,'minor':0}]
                if change=='socket': s['linux']['seccomp']['syscalls'][0]['names'].append('socket')
                if change=='hooks': s['hooks']={'prestart':[{'path':'/fixture'}]}
                if change=='namespace': s['linux']['namespaces'][3]['path']='/proc/self/ns/net'
                if change=='entrypoint': s['process']['args']=['/bin/false']
                with self.assertRaises(r.Refused):r.audit(s,'python',self.profile)
    def test_requires_delegated_rootless_engine(self):
        for rootless,controllers in [(False,['memory','pids','cpu']),(True,['cpu'])]:
            with self.assertRaises(r.Refused):r.check_host({'host':{'security':{'rootless':rootless},'cgroupVersion':'v2','cgroupControllers':controllers}})
    def test_regular_local_source_and_pin(self):
        with tempfile.TemporaryDirectory() as temp:
            base=Path(temp); raw=b'print(42)\n'; sha=hashlib.sha256(raw).hexdigest()
            (base/'ok.py').write_bytes(raw)
            self.assertEqual(r.verified_source(base,'ok.py',sha),raw)
            (base/'alias.py').symlink_to(base/'ok.py')
            (base/'aliasdir').symlink_to(base,target_is_directory=True)
            os.mkfifo(base/'fifo.py')
            for f,h in [('alias.py',sha),('aliasdir/ok.py',sha),('../ok.py',sha),('ok.py','a'*64),('fifo.py',sha)]:
                with self.subTest(f),self.assertRaises((OSError,r.Refused)):r.verified_source(base,f,h)
    def test_wall_time_and_output_caps(self):
        status,raw=r.bounded([sys.executable,'-I','-c','print(42)'],{},timeout=2)
        self.assertEqual((status,raw),(0,b'42\n'))
        with self.assertRaises(r.Refused):r.bounded([sys.executable,'-I','-c','print("x"*1000)'],{},limit=16)
        with self.assertRaises(r.Refused):r.bounded([sys.executable,'-I','-c','import time;time.sleep(2)'],{},timeout=.1)
    def test_acknowledgement_and_image_id_required(self):
        with self.assertRaises(r.Refused):r.replay('python','.','file.py','0'*64,'sha256:'+'0'*64,False)
        with self.assertRaises(r.Refused):r.replay('python','.','file.py','0'*64,'latest',True)
