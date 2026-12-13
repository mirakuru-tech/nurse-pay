# 読み取りルールのテスト（macOSの osascript が必要）: python3 tests/run_cases.py
# 税金の計算（国税庁の令和8年分の税額表の値と比べる）と、
# ダミーの書類テキスト（公的様式や各社の書き方を想定）から、項目が読めるかを確認する
import json,re,subprocess,sys
import os,tempfile
HERE=os.path.dirname(os.path.abspath(__file__))
S=tempfile.mkdtemp()+'/'
s=open(os.path.join(HERE,'..','index.html'),encoding='utf8').read()
js=re.search(r'<script>([\s\S]*)</script>',s).group(1).replace('/* 初期化 */','window.__t={p:parseDoc,d:dailyWithholding,m:monthlyWithholding};/* 初期化 */')
pre='''var els={};function mk(){return {value:"",style:{},hidden:false,options:[],addEventListener(){},setAttribute(){},querySelectorAll(){return []},firstElementChild:{style:{}}}}
var document={getElementById:function(i){return els[i]||(els[i]=mk())},querySelectorAll:function(){return []},head:{}};
var localStorage={getItem:function(){return null},setItem:function(){}};var window=this;
'''
cases=json.load(open(os.path.join(HERE,'cases.json'),encoding='utf8'))
# 税金の確認用：(日額, 丙欄の税額) 国税庁「令和8年分 源泉徴収税額表（日額表）」
DAILY=[(9799,0),(9800,1),(10000,8),(12000,79),(15000,193),(20000,419),(23999,738),(24000,746),(26500,1001),(32500,2226),(57500,8608)]
# (社会保険料を引く前の月額, 社会保険料, 扶養人数, 甲欄の税額) 電算機計算の特例の式を手で計算した値
MONTHLY=[(100000,0,0,0),(200000,0,0,4340),(300000,0,0,7910),(300000,0,1,6300)]
post='var C='+json.dumps(cases,ensure_ascii=False)+';\nfor(var i=0;i<C.length;i++){var r=__t.p(C[i][1]).out;print(C[i][0]+"\\t"+JSON.stringify({name:r.name,payType:r.payType,rate:r.rate,hours:r.hours,days:r.days,fare:r.fare,fareType:r.fareType}))}'
post+=';\n'+json.dumps(DAILY)+'.forEach(function(c){print("日額"+c[0]+"円\\t"+(__t.d(c[0])===c[1]?"OK":"NG "+__t.d(c[0])))});\n'
post+=json.dumps(MONTHLY)+'.forEach(function(c){var g=__t.m(c[0],c[1],c[2]);print("月額"+c[0]+"円・扶養"+c[2]+"人\\t"+(g===c[3]?"OK":"NG "+g))});'
open(S+'tc.js','w').write(pre+js+post)
open(S+'runc.js','w').write('''ObjC.import("Foundation");
var s=ObjC.unwrap($.NSString.stringWithContentsOfFileEncodingError("%stc.js",4,null));
var out=[];function print(x){out.push(x)}
try{eval(s)}catch(e){out.push("ERR "+e)}
out.join("\\n")'''%S)
res=subprocess.run(['osascript','-l','JavaScript',S+'runc.js'],capture_output=True,text=True).stdout.strip().split('\n')
bad=0
tax=res[len(cases):];res=res[:len(cases)]
taxbad=sum('\tOK' not in l for l in tax)+(len(tax)!=len(DAILY)+len(MONTHLY))
print('\n'.join(tax))
print("tax failures:",taxbad,"/",len(DAILY)+len(MONTHLY))
for line,c in zip(res,cases):
    if '\t' not in line: print(line);continue
    cid,j=line.split('\t');got=json.loads(j);exp=c[2]
    diffs=[f"{k}: want {v!r} got {got.get(k)!r}" for k,v in exp.items() if got.get(k)!=v]
    # unexpected name when none expected
    if 'name' not in exp and got.get('name'):diffs.append(f"name: want none got {got['name']!r}")
    print(("OK   " if not diffs else "FAIL ")+cid, "; ".join(diffs)); bad+=bool(diffs)
print("failures:",bad,"/",len(cases))
