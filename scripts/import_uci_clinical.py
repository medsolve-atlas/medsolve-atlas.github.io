"""Produce the benchmark records from official UCI metadata, licenses and the pinned CSVs."""
from pathlib import Path
import csv, json, hashlib, importlib.util, io, sys, contextlib
BASE=Path(__file__).resolve().parents[1]
DATA=None
OUT=BASE/'dist/verification'
CODE='verification/uci-clinical.py'
CHECK='2026-12-09'
module=importlib.util.spec_from_file_location('uci_checker',OUT/'uci-clinical.py')
ck=importlib.util.module_from_spec(module); module.loader.exec_module(ck)
import sklearn,numpy
from urllib.parse import unquote

# Dataset ID, task, condition, source target, permitted features, interpretive scope.
rows=[
(14,'原発乳がんの病理区分から観察期間中の再発ラベルを推定する','Predict recorded breast cancer recurrence from tumor categories','乳がん','Breast cancer','Class','tumor-size|inv-nodes|node-caps|deg-malig|breast|breast-quad','追跡期間が行ごとに定義されないため、一定年数での再発率は評価しない。','Recurrence is recorded without a uniform time horizon in this table.'),
(17,'穿刺吸引細胞診の核形態で乳房腫瘤の良悪性を識別する','Distinguish benign and malignant breast masses from cytology measurements','乳房腫瘤','Breast masses','Diagnosis','radius1|texture1|perimeter1|area1|smoothness1|compactness1|concavity1|concave_points1|symmetry1|fractal_dimension1','入力は穿刺吸引検体の核形態をまとめた10種類の平均値。','The ten input measurements summarize average cell-nucleus morphology from fine-needle aspirates.'),
(33,'皮膚生検を使わず紅斑鱗屑性疾患6群の記録分類を再現する','Recover six erythemato-squamous disease labels from clinical signs alone','紅斑鱗屑性疾患','Erythemato-squamous disorders','class','erythema|scaling|definite-borders|itching|koebner phenomenon|polygonal papules|follicular papules|oral-mucosal involvement|knee elbow involvement|scalp involvement','皮膚所見だけを使い、組織病理の採点欄は入力から外す。','Use observable skin findings. Histopathology scores are excluded from predictors.'),
(45,'症状・安静時検査・運動負荷所見で冠動脈疾患の収載区分を予測する','Predict the recorded coronary disease category from symptoms and noninvasive measurements','冠動脈疾患','Coronary artery disease','num','cp|trestbps|chol|fbs|restecg|thalach|exang|oldpeak|slope','Cleveland公開表のnum>0を陽性、0を陰性とする。造影下の血管数は入力から外す。','Use the Cleveland release and binarize num at greater than zero. Exclude the fluoroscopic vessel count.'),
(161,'BI-RADS判定を伏せて乳房腫瘤の形状・辺縁・濃度から病理区分を推定する','Predict mammographic mass severity from shape, margin and density without BI-RADS','乳房腫瘤','Breast masses','Severity','Shape|Margin|Density','医師のBI-RADS評価を使用せず、3種類の所見コードの情報量を測る。','Three descriptor codes are available. The radiologist’s BI-RADS assessment is withheld.'),
(174,'発声のゆらぎから未知話者のパーキンソン病研究群を識別する','Classify Parkinson study-group membership in held-out speakers from phonation features','パーキンソン病','Parkinson disease','status','NHR|HNR|RPDE|DFA|spread1|spread2|D2|PPE','複数発声を収録した同一話者の全記録を同じ分割に置く。音声や個人識別情報を公開しない。','Multiple phonations belong to each speaker. Keep all recordings from the same speaker together and use only derived measurements.'),
(189,'発声の音響特徴だけで未知話者のパーキンソン病運動スコアを推定する','Estimate motor UPDRS in previously unseen speakers using voice-derived measures','パーキンソン病','Parkinson disease','motor_UPDRS','Jitter(%)|Jitter(Abs)|Jitter:RAP|Jitter:PPQ5|Jitter:DDP|Shimmer|Shimmer(dB)|NHR|HNR|RPDE|DFA|PPE','目的変数は補間された運動UPDRS。総UPDRS・観測時刻・対象者コードを説明変数に含めない。','The motor UPDRS values are interpolated. Total UPDRS, observation time and subject codes are excluded as predictors.'),
(193,'胎児心拍陣痛図の計測特徴から3段階の胎児状態判定を再現する','Predict three fetal-state annotations from cardiotocogram measurements','胎児状態評価','Fetal monitoring','NSP','LB|AC|FM|UC|DL|DS|DP|ASTV|MSTV|ALTV|MLTV|Width|Min|Max|Nmax|Nzeros|Mode|Mean|Median|Variance|Tendency','専門家の正常・疑い・病的の分類を対象とし、別の判定列CLASSは入力から外す。','Use the normal, suspect and pathological expert categories. Exclude the alternative annotation CLASS.'),
(212,'骨盤・脊柱の6計測値から椎間板ヘルニアとすべり症を識別する','Distinguish hernia, spondylolisthesis and normal labels from six biomechanical measurements','脊椎疾患','Spinal disorders','class','pelvic_incidence|pelvic_tilt|lumbar_lordosis_angle|sacral_slope|pelvic_radius|degree_spondylolisthesis','観測値は骨盤と腰椎の形態を表す。正常を含む3群を評価する。','Pelvic and lumbar measurements are used to distinguish the two disorders and a normal category.'),
(225,'血清生化学の8項目から肝疾患群と対照群の登録ラベルを識別する','Distinguish the recorded liver-disease group from controls using eight serum tests','肝疾患','Liver disease','Selector','TB|DB|Alkphos|Sgpt|Sgot|TP|ALB|A/G Ratio','ビリルビン・肝酵素・血清蛋白から、収載時の群ラベルを予測する。病型や将来の発症は評価しない。','Bilirubin, enzymes and serum proteins are used to predict the recorded group, without a subtype or future-onset endpoint.'),
(264,'連続脳波の先行区間で学習し後半の開眼・閉眼を判定する','Predict eye-open versus eye-closed state on a later segment of a continuous EEG','脳波計測','EEG methods','eyeDetection','AF3|F7|F3|FC5|T7|P7|O1|O2|P8|T8|FC6|F4|F8|AF4','単一連続記録。隣接サンプルの漏洩を抑えるため開発区間と評価区間の間を空ける。','This is one continuous recording. A chronological gap separates development and evaluation to limit adjacency leakage.'),
(277,'肺がん手術前の機能・症状で術後1年の生存区分を推定する','Predict the one-year mortality label after lung cancer surgery from preoperative findings','肺がん','Lung cancer','Risk1Yr','DGN|PRE4|PRE5|PRE6|PRE7|PRE8|PRE9|PRE10|PRE11|PRE14','術前に記録された呼吸機能、症状、腫瘍区分を使用する。対象は実際に切除術を受けた標本。','Preoperative respiratory function, symptoms and tumor category describe a cohort already selected for resection.'),
(336,'腎機能と血算の計測値で慢性腎臓病データセットの登録区分を識別する','Identify the recorded CKD label from kidney function and hematology measures','慢性腎臓病','Chronic kidney disease','class','bp|sg|al|su|bgr|bu|sc|sod|pot|hemo|pcv|wbcc|rbcc','診断に用いられ得る検査が含まれるため、評価対象を同時点のラベル再現に限定する。','Some laboratory measurements can contribute to diagnosis. This evaluates concurrent label reconstruction.'),
(451,'血中代謝・脂肪組織マーカーは乳がん症例対照ラベルを識別できるか','Discriminate breast cancer case-control labels using circulating metabolic markers','乳がん','Breast cancer','Classification','Glucose|Insulin|HOMA|Leptin|Adiponectin|Resistin|MCP.1','Coimbraの小規模症例対照標本を対象とする。住民検診での陽性的中率は推定できない。','The Coimbra cohort is a small case-control sample. Its class proportions do not measure population screening prevalence.'),
(519,'左室駆出率と基礎検査で心不全の観測可能な90日死亡を予測する','Predict observable 90-day mortality in heart failure from baseline clinical tests','心不全','Heart failure','death_event','ejection_fraction|serum_creatinine|serum_sodium|platelets|creatinine_phosphokinase|anaemia','90日以内の死亡を1、90日後の死亡または90日以上の生存観察を0とし、90日未満で生存打切りは除外する。追跡時間を入力に使わない。','Death by day 90 counts as 1; later death or survival observed through day 90 counts as 0. Exclude people censored alive earlier and withhold follow-up time from predictors.'),
(529,'自覚症状から糖尿病調査の陽性・陰性ラベルを推定する','Predict the recorded diabetes survey label from reported symptoms','糖尿病','Diabetes','class','polyuria|polydipsia|sudden_weight_loss|weakness|polyphagia|visual_blurring|itching|irritability|delayed_healing|partial_paresis|muscle_stiffness','多尿・口渇などの回答から収載時の区分を再現する。将来の発症予測とは区別する。','Symptoms including polyuria and thirst were recorded at enrollment. The label describes that assessment.'),
(565,'移植前の情報で小児造血幹細胞移植後の観測可能な1年死亡を予測する','Predict observable one-year mortality after pediatric stem-cell transplant from pretransplant features','小児造血器疾患','Pediatric hematology','survival_status','Stemcellsource|Donorage35|Gendermatch|ABOmatch|Disease|Riskgroup|Txpostrelapse|HLAmatch|HLAmismatch|Recipientage10','移植後の合併症や再発は入力から除外。365日以内の死亡を1、以後の死亡・365日以上観察中の生存を0とし、それ以前で生存打切りは除く。','Exclude post-transplant complications and relapse. Count death by day 365 as 1 and later death or survival observed through day 365 as 0. Exclude earlier censoring while alive.'),
(732,'筆記課題の速度・所要時間でアルツハイマー病研究群を識別する','Distinguish Alzheimer study-group membership using handwriting times and speeds','アルツハイマー病','Alzheimer disease','class','~handwriting','筆跡線・氏名を使用せず25課題の時間・速度の集計だけを用いる。群の識別成績は認知症診断性能を保証しない。','Use only time and speed summaries across 25 tasks, with no handwritten traces or names. This evaluates group membership in the source cohort.'),
(759,'ヒト神経膠腫の既報体細胞変異の有無から登録グレード群を識別する','Distinguish recorded glioma grade groups using published tumor mutation indicators','神経膠腫','Glioma','Grade','IDH1|TP53|ATRX|PTEN|EGFR|CIC|MUC16|PIK3CA|NF1|PIK3R1|FUBP1|RB1|NOTCH1|BCOR|CSMD3|SMARCA4|GRIN2A|IDH2|FAT4|PDGFRA','公開表の遺伝子別の有無フラグを用いる。配列・個人属性・症例番号を入力にせず、低グレード群と膠芽腫の記録区分を予測する。','Predict the recorded lower-grade versus glioblastoma grouping from released binary mutation indicators. Omit sequences, demographics and case codes from inputs.'),
(863,'妊娠中の血圧・血糖・体温・心拍数から登録リスク3群を区別する','Classify three recorded maternal risk levels from vital signs and blood glucose','妊娠期のリスク評価','Maternal health','RiskLevel','SystolicBP|DiastolicBP|BS|BodyTemp|HeartRate','測定値が完全一致する行を同じ分割に置く。3群は配布先の評価であり、産科転帰の観察値ではない。','Identical measurement profiles are grouped. The three labels are source-assigned risk categories, rather than observed obstetric outcomes.'),
(915,'初回評価の病理・TNMから分化型甲状腺がんの記録再発を予測する','Predict recorded differentiated thyroid cancer recurrence using pathology and TNM findings','分化型甲状腺がん','Differentiated thyroid cancer','Recurred','Adenopathy|Pathology|Focality|T|N|M','治療反応・既成リスク判定は入力に含めず、固定年数の再発時点は仮定しない。','Withhold treatment response and the assigned risk score. The published recurrence category has no imposed fixed-year horizon.'),
(936,'健康状態・睡眠負担から高齢者が回答した受診医師数の区分を予測する','Predict survey categories of number of doctors seen from older adults’ health and sleep burdens','高齢者保健','Geriatric health services','Number_of_Doctors_Visited','Physical_Health|Mental_Health|Dental_Health|Trouble_Sleeping|Prescription_Sleep_Medication|Stress_Keeps_Patient_from_Sleeping|Pain_Keeps_Patient_from_Sleeping|Bathroom_Needs_Keeps_Patient_from_Sleeping','自記式調査の受診医師数区分を対象とする。適切な受診回数を推奨する目的ではない。','The target is the participant-reported category of doctors seen. It describes utilization in the survey.'),
]

def loc(ja,en):return {'ja':ja,'en':en}

def emit():
 records=[]; manifest=[]
 for j,(key,tja,ten,dja,den,target,cols,nja,nen) in enumerate(rows):
    m=json.loads((DATA/f'{key}.json').read_text())
    p=DATA/f'{key}.csv'; page=(DATA/f'{key}.html').read_bytes()
    assert b'creativecommons.org/licenses/by/4.0' in page and m['data_url'].startswith('https://archive.ics.uci.edu/static/public/')
    feats=cols.split('|')
    if cols=='~handwriting':feats=[f'{name}{i}' for i in range(1,26) for name in ('air_time','paper_time','mean_speed_in_air','mean_speed_on_paper')]
    props={v['name']:v['type'] for v in m['variables']}
    uid=f'MS-B{1000+j}'
    source_url=m['repository_url']; doi=unquote(m['dataset_doi']).removeprefix('https://doi.org/'); mode='regression' if key==189 else 'classification'
    numeric=[s for s in feats if props.get(s) in ('Integer','Continuous','Real') or key==732]
    if key in (14,161,565,759,915,936):numeric=[]
    s=dict(id=uid,uci_id=key,doi=doi,record=source_url,data=m['data_url'],license='CC BY 4.0',sha256=hashlib.sha256(p.read_bytes()).hexdigest(),mode=mode,features=feats,numeric=numeric,target=target)
    if key==45:s['label_rule']='presence'
    if key in (519,565):s.update(label_rule='horizon',label_aux=['time' if key==519 else 'survival_time'],horizon=90 if key==519 else 365)
    if key==174:s.update(subject='name',subject_suffix=True)
    if key==189:s.update(subject='subject#')
    if key==264:s.update(chronological=True)
    data=ck.dataset(p,s)
    train,test=ck.partition(data,s)
    if mode=='classification':
      if any({r[2] for r in subset}!={r[2] for r in data} for subset in [train,test]): raise ValueError((key,'absent class'))
    score,version=ck.baseline(train,test,s)
    s['rows']={'eligible':len(data),'train':len(train),'test':len(test)}
    s['reference_baseline']={'score':score,'sklearn':version,'numpy':numpy.__version__}
    s['checked']=CHECK
    s['creators']=m.get('creators') or []
    s['license_url']='https://creativecommons.org/licenses/by/4.0/'
    manifest.append(s)
    if key==264:
      splitja='先頭75%で開発し、続く5%を空け、末尾20%から開発側と同一の特徴行を除いた集合で評価する。'
      spliten='Develop on the first 75%, leave a 5% gap, and evaluate the last 20% after removing rows identical to development features.'
    else:
      splitja='同一特徴の行と既知の同一対象者を連結して同じ群とし、ラベルを使わず決定的ハッシュ順に先頭ceil(群数/5)を評価に固定する。'
      spliten='Connect identical feature profiles and known repeated subjects into groups. Order their keys by deterministic hash, without labels, and hold out the first ceil(group count/5).'
    feats_desc=', '.join(feats) if cols!='~handwriting' else 'air_time, paper_time, mean_speed_in_air, mean_speed_on_paper × tasks 1–25'
    metric=loc('平均絶対誤差（運動UPDRS点）','Mean absolute error in motor UPDRS points') if mode=='regression' else loc('均衡正解率（クラス別再現率の単純平均）','Balanced accuracy (the unweighted mean of class recalls)')
    formula=r'\mathrm{MAE}=n^{-1}\sum_i|y_i-\hat y_i|' if mode=='regression' else r'\mathrm{BA}=K^{-1}\sum_{k=1}^K\frac{TP_k}{TP_k+FN_k}'
    target_ja='基準木のMAEより5%以上小さい。' if mode=='regression' else '基準木の均衡正解率をbとして、b+0.05(1−b)以上。'
    target_en='Require MAE ≤0.95 times the reference tree MAE.' if mode=='regression' else 'Require balanced accuracy ≥ b+0.05(1−b), where b is the reference tree score.'
    sources=[dict(title=m['name']+' — UCI dataset and study documentation',url=source_url,doi=doi)]
    intro=m.get('intro_paper') or {}
    if intro.get('DOI') and str(intro['DOI']).lower().startswith('10.'):
       paper_doi=unquote(intro['DOI'].strip())
       sources.append(dict(title=intro['title'],url='https://doi.org/'+paper_doi,doi=paper_doi))
    r=dict(id=uid,type='B',origin='benchmark',status='OPEN',checked=CHECK,history=[],difficulty='advanced',title=loc(tja,ten),disease=loc(dja,den),field=loc('生体信号解析','Biomedical signal analysis') if key in [174,189,193,264,732] else loc('臨床データ科学','Clinical data science'),background=loc(nja,nen),definition=loc(f'公開表の目的列 {target} を推定する。許可する入力は {feats_desc}。{splitja}', f'Predict the endpoint from the public {target} column with allowed inputs {feats_desc}. {spliten}'),known=loc(f'{m["name"]} に測定値と観察ラベルが公開されている。固定版で本規約の対象は{len(data)}行、開発{len(train)}行、評価{len(test)}行。',f'The {m["name"]} release provides observations and annotations. Under this protocol {len(data)} rows are eligible, with {len(train)} for development and {len(test)} for evaluation.'),gap=loc('指定列に限定したモデルが登録分割で浅い決定木の比較基準を満たすかを検証する。元の臨床課題に既報のモデルが存在しても比較可能。','Evaluate whether a model restricted to the specified inputs meets a prespecified comparison against a shallow decision tree on this split. Prior models can be compared under the same protocol.'),formula=formula,criteria=loc(target_ja+' 独立者が固定版・分割・基準・提出モデルを再現し、漏洩と先行研究を確認する。対象はこの公開ベンチマークに限定。',target_en+' Independent reviewers reproduce the archive, split, baseline and submitted model, and audit leakage and prior work. The decision applies only to this benchmark.'),assumptions=loc('CC BY 4.0の公開表を手元で使用し、個人を特定する情報・原データ・個別予測を投稿しない。外部データ・事前学習重みを除く。前処理は開発行で学習し、モデルを凍結してから評価する。','Use the CC BY 4.0 release locally. Publish aggregate outputs and code only. Exclude external data and pretrained models. Fit preprocessing on development rows and freeze the model before scoring.'),metrics=metric,importance=loc(f'{dja}の研究で利用される測定値を、入力制約と再現可能な比較基準のもとで評価できる。',f'The protocol measures the information in specific variables for {den.lower()} under auditable input and comparison rules.'),verification=loc(f'uci-clinical-sources.json を同じ場所に置き、{CODE} の split / baseline / score に {uid} とdata.csvを渡す。SHA-256照合後、深さ3・葉最少5の決定木と固定行の予測を再採点する。再識別や独立性を推定せず、同一施設内の再評価として解釈する。',f'Place uci-clinical-sources.json beside the checker. Run {CODE} split / baseline / score with {uid} and data.csv. Verify SHA-256 and rescore fixed rows against a depth-three tree with at least five training observations per leaf. Grouping by identical rows does not establish external-cohort performance.'),verificationCode=CODE,sources=sources,datasets=[dict(name=m['name']+' · UCI · CC BY 4.0',url=source_url)])
    records.append(r)
    print(uid,key,len(data),len(train),len(test),round(score,6))
 (OUT/'uci-clinical-sources.json').write_text(json.dumps(dict(source='UCI Machine Learning Repository',checked=CHECK,records=manifest),indent=2,ensure_ascii=False)+'\n')
 (BASE/'catalog/uci_clinical.json').write_text(json.dumps(records,indent=2,ensure_ascii=False)+'\n')
if __name__=='__main__':
 import argparse
 import urllib.request
 parser=argparse.ArgumentParser(description=__doc__)
 parser.add_argument('--cache', required=True,type=Path,help='Local private directory for the public source tables, pages and metadata. Keep it outside the published tree.')
 parser.add_argument('--fetch', action='store_true',help='Download selected source tables into the local cache before regenerating')
 args=parser.parse_args()
 DATA=args.cache
 if DATA.resolve().is_relative_to(BASE.resolve()) and args.fetch:
    parser.error('Use a cache outside the repository for source rows.')
 if args.fetch:
    DATA.mkdir(parents=True,exist_ok=True)
    for entry in rows:
       key=entry[0]
       api='https://archive.ics.uci.edu/api/dataset?id='+str(key)
       with urllib.request.urlopen(api,timeout=45) as response:
          metadata=json.load(response)['data']
       (DATA/f'{key}.json').write_text(json.dumps(metadata))
       for suffix,url in [('html',metadata['repository_url']),('csv',metadata['data_url'])]:
          if not url.startswith('https://archive.ics.uci.edu/'):
             raise ValueError('Unexpected provider URL')
          with urllib.request.urlopen(url,timeout=60) as response:
             body=response.read(30_000_001)
          if len(body)>30_000_000: raise ValueError('Unexpected source table size')
          (DATA/f'{key}.{suffix}').write_bytes(body)
 emit()
