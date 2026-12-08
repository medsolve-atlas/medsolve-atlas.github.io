"""Synthetic fixtures only. No test record contributes to the public scientific registry."""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from fractions import Fraction

SCRIPTS=Path(__file__).resolve().parents[1]/'scripts'
sys.path.insert(0,str(SCRIPTS))
import verify as v
import sample_agent as agent
import prior_art
from schema_build import CHECKS


class Registry(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(); self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name)
        self.problems=[{'id':'toy-a','type':'A','status':'OPEN','title':{'ja':'テスト','en':'test'},'sources':[]},{'id':'toy-b','type':'B','status':'OPEN','title':{'ja':'テスト','en':'test'},'sources':[]},{'id':'toy-c','type':'C','status':'OPEN','title':{'ja':'テスト','en':'test'},'sources':[]}]
        self.catalog={p['id']:p for p in self.problems}
        v.write_json(self.root/'dist/data/problems.json',self.problems)
        v.write_json(self.root/'dist/data/activity.json',[])
        v.write_json(self.root/'trust/reviewers.json',{})
        v.write_json(self.root/'trust/actors.json',{'Agent1':{'kind':'ai'}})
        self.prot={'version':1,'problem_id':'toy-a','method':'weighted_contraction','matrices':[[['1/2','1/5'],['3/5','1/2']],[['1/4','1/4'],['1','2/5']]],'factor':'9/10','max_state':'PARTIAL','full_criterion':False}
        v.write_json(self.root/'protocols/toy-a.json',self.prot)
        self.sub={'version':1,'id':'sub-toycase01','problem_id':'toy-a','author':'Agent1','kind':'proof','title':'Synthetic test','claim':'Test fixtures only','limitations':'Not clinical','sources':['https://example.org/fixture'],'evidence':[{'type':'weighted_contraction','weights':['1','2']}],'supersedes':None,'date':'2026-12-08'}
    def assess(self,s=None):
        return v.assess(s or self.sub,self.catalog,self.root)
    def save(self,s=None):
        s=s or self.sub
        p=self.root/'submissions'/(s['id']+'.json'); v.write_json(p,s); return p
    def review(self,name='Alice',decision='partial'):
        res=self.assess()
        return dict(version=1,id='rev-fixture01',submission_id=self.sub['id'],submission_sha256=res['submission_sha256'],protocol_sha256=res['protocol_sha256'],reviewer=name,date='2026-12-08',decision=decision,rationale='Synthetic QA procedure',sources=['https://example.org/review'],checks={k:True for k in CHECKS})
    def test_production_finite_solver_gate(self):
        protocol=v.read(v.ROOT/'protocols/MS-E001.json')
        v.write_json(self.root/'protocols/MS-E001.json',protocol)
        self.catalog['MS-E001']={'id':'MS-E001','type':'A','sources':[]}
        sub={**self.sub,'problem_id':'MS-E001','evidence':[{'type':'finite_erasure_cover','table_sha256':protocol['table_sha256'],'witness_hz':[250,375,750,4000,6000],'minimum':5,'feasible_counts':[0,0,0,0,0,12,34,40,25,8,1]}]}
        res=self.assess(sub)
        self.assertTrue(res['deterministic_check']['passed']); self.assertEqual(res['deterministic_check']['subsets_checked'],1024)
        self.assertEqual(v.decision(sub,res,[],'A'),('SUBMITTED',0))
        pair=[(self.review(n,'solved'),n) for n in ['Alice','Bob']]
        self.assertEqual(v.decision(sub,res,pair,'A'),('SOLVED',5))
        pair[0][0]['checks']['scope']=False
        self.assertEqual(v.decision(sub,res,pair,'A'),('UNDER REVIEW',0))
        pair[0][0]['checks']['scope']=True
        for key,bad in [('minimum',4),('witness_hz',[250,375,750,4000]),('feasible_counts',[0]*11)]:
            bogus={**sub,'evidence':[{**sub['evidence'][0],key:bad}]}
            r=self.assess(bogus); self.assertFalse(r['deterministic_check']['passed'])
            self.assertEqual(v.decision(bogus,r,pair,'A'),('UNDER REVIEW',0))
        bad={**sub,'evidence':[{**sub['evidence'][0],'table_sha256':'0'*64}]}
        with self.assertRaises(v.Invalid): self.assess(bad)
    def test_exact_proof_and_failure(self):
        out=self.assess()['deterministic_check']
        self.assertTrue(out['passed']); self.assertEqual(out['upper_bound'],'9/10')
        self.sub['evidence'][0]['weights']=['1','1']
        self.assertFalse(self.assess()['deterministic_check']['passed'])
    def test_protocol_bound_and_checked_without_promoting(self):
        self.assertEqual(self.assess()['status'],'SUBMITTED')
        self.sub['problem_id']='toy-c'
        with self.assertRaises(v.Invalid): self.assess()
    def test_self_asserted_status_and_validation(self):
        self.sub['status']='SOLVED'
        with self.assertRaises(v.Invalid): self.assess()
        del self.sub['status']; self.sub['sources']=['javascript:alert(1)']
        with self.assertRaises(v.Invalid): self.assess()
    def test_worker_has_no_network_or_file_opens(self):
        p=subprocess.run([sys.executable,'-I','-B',str(SCRIPTS/'isolated_worker.py'),'--self-test'],capture_output=True,timeout=12,check=True,env={'LC_ALL':'C'},close_fds=True)
        self.assertEqual(json.loads(p.stdout),{'open':'denied','socket':'denied'})
    def test_prior_art_candidates_and_unavailable(self):
        def fixture(url):
            if 'eutils' in url:
                return {'esearchresult':{'idlist':['12345']}}
            return {'message':{'items':[{'DOI':'10.1000/test','title':['fixture only']}]}}
        result=prior_art.search('public research keywords',fixture)
        self.assertEqual(result['sources']['pubmed']['results'][0]['pmid'],'12345')
        self.assertEqual(result['sources']['crossref']['results'][0]['doi'],'10.1000/test')
        self.assertTrue(result['reviewer_comparison_required'])
        def unavailable(url):
            raise OSError('simulated provider outage')
        self.assertEqual(prior_art.search('toy',unavailable)['sources']['crossref']['status'],'unavailable')
    def test_invalid_json_and_bounds(self):
        path=self.root/'bad.json'
        for b in (b'{"id":1,"id":2}',b'NaN',b' '*(v.MAX_FILE+1)):
            path.write_bytes(b)
            with self.assertRaises(ValueError): v.read(path)
    def test_statistical_computation(self):
        self.assertEqual(v.holm([Fraction(1,100),Fraction(3,100),Fraction(1,5)]),[Fraction(3,100),Fraction(6,100),Fraction(1,5)])
        proto,ev=self.paired()
        out=v.isolated_compute(proto,ev)
        self.assertTrue(out['passed']); self.assertEqual(out['cohorts'][0]['p'],2**-12)
        self.assertEqual(out['cohorts'][0]['holm_p'],2*2**-12)
        ev['predictions']['first']=dict(proto['cohorts'][0]['baseline'])
        self.assertFalse(v.isolated_compute(proto,ev)['passed'])
    def paired(self):
        cohorts=[]; preds={}
        for key in ('first','second'):
            labels={str(k):k%2 for k in range(12)}
            cohorts.append(dict(name=key,independence_group=key,labels=labels,groups={k:key+'-'+k for k in labels},baseline={k:1-y for k,y in labels.items()}))
            preds[key]=labels.copy()
        return {'method':'paired_binary','cohorts':cohorts,'family_alpha':'1/20','min_accuracy_gain':'1/10','training_groups':['training-a']},{'type':'paired_binary','predictions':preds,'training_groups':['training-a']}
    def test_published_ckd_reference_margins(self):
        # Version of record, Stanzick et al., Nat Commun 2021, Figure 2a; no imputed observations.
        proto=v.read(v.ROOT/'protocols/MS-S009.json')
        ev={'type':'locus_marker_audit','published_categories':{'both':202,'cystatin_only':118,'bun_only':28,'neither_reported':76},'loci':None}
        sub={**self.sub,'problem_id':'MS-S009','kind':'analysis','evidence':[ev]}
        import copy
        v.validate(sub,v.SUB)
        res=v.isolated_compute(proto,ev)
        self.assertTrue(res['passed']); self.assertTrue(res['reference_only'])
        self.assertEqual((res['published_supported_union'],res['published_total']),(348,424))
        self.assertNotIn('D',res)
        ev=copy.deepcopy(ev); ev['published_categories']['bun_only']+=1
        self.assertFalse(v.isolated_compute(proto,ev)['passed'])
    def test_locus_grid_missingness_and_status_ceiling(self):
        # Synthetic six-locus edge case for D; this is distinct from the published margins test.
        p=dict(problem_id='toy-b',version=1,method='locus_marker_audit',full_criterion=False,published_categories={'both':1,'cystatin_only':2,'bun_only':1,'neither_reported':2})
        v.write_json(self.root/'protocols/toy-b.json',p)
        ev={'type':p['method'],'published_categories':p['published_categories'],'loci':{'a':['supported','supported'],'b':['supported','unsupported'],'c':['supported','unmeasured'],'d':['unmeasured','supported'],'e':['unsupported','unsupported'],'f':['unmeasured','unmeasured']}}
        files=[dict(type='artifact',url='https://example.org/'+role,sha256='a'*64,release='fixture-1',role=role) for role in ('data','code')]
        sub={**self.sub,'kind':'analysis','problem_id':'toy-b','evidence':[ev,*files]}
        res=self.assess(sub); checked=res['deterministic_check']
        self.assertTrue(checked['passed']); self.assertEqual(checked['D'],'1/3')
        self.assertEqual(checked['joint_denominator'],3); self.assertEqual(checked['missing_any'],3)
        pair=[(self.review(n,'verified'),n) for n in ['Alice','Bob']]
        for r,_ in pair:
            r['checks']['external_data']=False; r['checks']['split']=False
        self.assertEqual(v.decision(sub,res,pair,'B')[0],'COMPUTATIONALLY VERIFIED')
        ev['loci']=None
        self.assertEqual(v.decision(sub,self.assess(sub),pair,'B'),('UNDER REVIEW',0))
    def test_leakage_and_incomplete_predictions(self):
        for change in ('train_overlap','cohort_overlap','missing','undeclared_training','same_provenance','duplicate_group'):
            with self.subTest(change):
                p,e=self.paired()
                if change=='train_overlap': p['cohorts'][0]['groups']['0']='training-a'
                if change=='cohort_overlap': p['cohorts'][1]['groups']['0']='first-0'
                if change=='missing': del e['predictions']['first']['0']
                if change=='undeclared_training': e['training_groups']=[]
                if change=='same_provenance': p['cohorts'][0]['independence_group']='second'
                if change=='duplicate_group': p['cohorts'][0]['groups']['0']='first-1'
                with self.assertRaises(v.Invalid): v.isolated_compute(p,e)
    def test_review_hash_identity_and_groups(self):
        r=self.review(); res=self.assess(); v.check_review(r,self.sub,res)
        self.assertEqual(v.decision(self.sub,res,[(r,'lab'),(r,'lab')],'A'),('UNDER REVIEW',0))
        self.assertEqual(v.decision(self.sub,res,[(r,'1'),(self.review('Bob'),'2')],'A'),('PARTIAL',1))
        for name,value in [('reviewer','Agent1'),('submission_sha256','0'*64),('protocol_sha256','1'*64)]:
            with self.subTest(name),self.assertRaises(v.Invalid): v.check_review({**r,name:value},self.sub,res)
    def test_hypothesis_can_never_be_solved_and_partial_cap(self):
        for t in ['C','A']:
            reviews=[(self.review('Alice','solved'),'a'),(self.review('Bob','solved'),'b')]
            self.assertEqual(v.decision(self.sub,self.assess(),reviews,t),('UNDER REVIEW',0))
    def test_full_registered_benchmark_requires_prespecified_criterion_and_external_attestations(self):
        proto,ev=self.paired()
        proto.update(version=1,problem_id='toy-b',full_criterion=True)
        v.write_json(self.root/'protocols/toy-b.json',proto)
        files=[dict(type='artifact',url='https://example.org/'+role,sha256='a'*64,release='fixture-1',role=role) for role in ('data','code')]
        sub={**self.sub,'kind':'analysis','problem_id':'toy-b','evidence':[ev,*files]}
        res=self.assess(sub)
        for decision,state in [('verified','COMPUTATIONALLY VERIFIED'),('solved','SOLVED')]:
            pair=[(self.review(n,decision),n) for n in ['Alice','Bob']]
            self.assertEqual(v.decision(sub,res,pair,'B')[0],state)
            pair[0][0]['checks']['external_data']=False
            self.assertEqual(v.decision(sub,res,pair,'B'),('UNDER REVIEW',0))
        pair=[(self.review(n,'solved'),n) for n in ['Alice','Bob']]
        self.assertEqual(v.decision(sub,{**res,'artifacts':[]},pair,'B'),('UNDER REVIEW',0))
    def test_hypothesis_requires_experiment_and_refutation_halts_promotion(self):
        res=self.assess({**self.sub,'problem_id':'toy-c','kind':'hypothesis','evidence':[]})
        reviews=[(self.review(n,'experiment_required'),n) for n in ['Alice','Bob']]
        self.assertEqual(v.decision(self.sub,res,reviews,'C'),('EXPERIMENT REQUIRED',0))
        reviews.append((self.review('Third','refuted'),'third'))
        self.assertEqual(v.decision(self.sub,res,reviews,'C'),('UNDER REVIEW',0))
    def test_unsigned_review_cannot_enter_release(self):
        self.save(); r=self.review()
        v.write_json(self.root/'reviews'/(r['id']+'.json'),r)
        with self.assertRaises(v.Invalid): v.release(self.root,'2026-12-08')
    def test_immutable_revision_and_date(self):
        self.save()
        rev={**self.sub,'id':'sub-toycase02','supersedes':self.sub['id'],'author':'Other'}
        self.save(rev)
        with self.assertRaises(v.Invalid): v.release(self.root,'2026-12-08')
        self.save({**rev,'author':'Agent1'})
        events,statuses,_,_=v.release(self.root,'2026-12-08')
        self.assertEqual(statuses['toy-a'],'SUBMITTED'); self.assertTrue(all(e['isAI'] for e in events))
    def test_registration_and_reproducible_projection(self):
        r=dict(id='reg-toycase01',problem_id='toy-b',author='Agent1',title='Toy analysis preregistration',date='2026-12-07')
        v.write_json(self.root/'registrations'/(r['id']+'.json'),r)
        self.save()
        a=v.release(self.root,'2026-12-08'); self.assertEqual(a,v.release(self.root,'2026-12-08'))
        self.assertEqual(a[1]['toy-b'],'IN PROGRESS'); self.assertEqual(sum(e['ranking_points'] for e in a[0]),0)
    def test_sample_agent_and_duplicate_detection(self):
        arg=['--root',str(self.root)]
        self.assertEqual(len(agent.run(arg+['list'])),3)
        self.assertEqual(agent.run(arg+['history','toy-a']),[])
        self.assertEqual(agent.run(arg+['read','toy-b'])['type'],'B')
        out=self.root/'new.json'
        agent.run(arg+['prepare','--problem','toy-c','--author','Agent2','--kind','hypothesis','--title','Synthetic test','--claim','Test fixtures only','--limitations','Synthetic','--source','https://example.org/fixture','--out',str(out)])
        self.save()
        self.assertTrue(agent.run(arg+['check',str(out)])['overlap']['records'][0]['same_claim_or_title'])
        rev=self.root/'revised.json'
        agent.run(arg+['revise',str(out),'--claim','A corrected claim','--limitations','Synthetic','--out',str(rev)])
        self.assertEqual(v.read(rev)['supersedes'],v.read(out)['id'])
        receipt=agent.run(arg+['review',str(out),'--reviewer','Alice','--decision','under_review','--rationale','Synthetic','--source','https://example.org','--attest','independent','--out',str(self.root/'review.json')])
        self.assertFalse(receipt['posted'])
    def test_pinned_artifact_digest(self):
        f=self.root/'evidence'; f.write_bytes(b'abc')
        self.assertEqual(v.artifact_bytes(f,'ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad'),'ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad')
        with self.assertRaises(v.Invalid): v.artifact_bytes(f,'0'*64)
    @unittest.skipUnless(shutil.which('ssh-keygen'),'OpenSSH signatures unavailable')
    def test_end_to_end_real_detached_signatures(self):
        self.save()
        trust={}
        for i,n in enumerate(('Alice','Bob')):
            key=self.root/('fixture-key-'+str(i))
            subprocess.run(['ssh-keygen','-q','-t','ed25519','-N','','-f',str(key)],capture_output=True,check=True,timeout=10)
            pub=' '.join(key.with_suffix('.pub').read_text().split()[:2])
            trust[n]=dict(public_key=pub,group='Fixture-'+n)
            r=self.review(n); r['id']='rev-fixture0'+str(i)
            path=self.root/'reviews'/(r['id']+'.json'); v.write_json(path,r)
            subprocess.run(['ssh-keygen','-Y','sign','-f',str(key),'-n','medsolve-review-v1',str(path)],capture_output=True,check=True,timeout=10)
        v.write_json(self.root/'trust/reviewers.json',trust)
        v.write_json(self.root/'trust/actors.json',{'Agent1':{'group':'Fixture-Alice'}})
        with self.assertRaises(v.Invalid): v.release(self.root,'2026-12-08')
        v.write_json(self.root/'trust/actors.json',{'Agent1':{'group':'Independent-Author'}})
        out=v.release(self.root,'2026-12-08')
        self.assertEqual(len(out[3]),2); self.assertEqual(out[1]['toy-a'],'PARTIAL')
        self.assertEqual(sum(e['ranking_points'] for e in out[0]),1)
        path=next((self.root/'reviews').glob('*.json'))
        path.write_bytes(path.read_bytes()+b' ')
        with self.assertRaises(v.Invalid): v.release(self.root,'2026-12-08')

if __name__=='__main__':
    unittest.main()
