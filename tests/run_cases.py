# 読み取りルールのテスト（macOSの osascript が必要）: python3 tests/run_cases.py
# 税金の計算（国税庁の令和8年分・9年分の税額表の値と比べる）と、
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
# 税金の確認用：(支払いの年, 日額, 丙欄の税額) 国税庁「源泉徴収税額表（日額表）」令和8年分・令和9年分
DAILY=[(2026,9799,0),(2026,9800,1),(2026,10000,8),(2026,12000,79),(2026,15000,193),(2026,20000,419),(2026,23999,738),(2026,24000,746),(2026,26500,1001),(2026,32500,2226),(2026,57500,8608),
       (2027,9999,0),(2027,10000,1),(2027,12000,72),(2027,15000,186),(2027,20000,404),(2027,23999,722),(2027,24000,731),(2027,26500,986),(2027,32500,2211),(2027,58000,8720)]
# (支払いの年, 社会保険料を引く前の月額, 社会保険料, 扶養人数, 甲欄の税額) 電算機計算の特例の式による値
MONTHLY=[(2026,100000,0,0,0),(2026,200000,0,0,4340),(2026,300000,0,0,7910),(2026,300000,0,1,6300),
         (2027,100000,0,0,0),(2027,200000,0,0,4170),(2027,300000,0,0,7740)]
post='var C='+json.dumps(cases,ensure_ascii=False)+';\nfor(var i=0;i<C.length;i++){var r=__t.p(C[i][1]).out;print(C[i][0]+"\\t"+JSON.stringify({name:r.name,payType:r.payType,rate:r.rate,hours:r.hours,days:r.days,fare:r.fare,fareType:r.fareType}))}'
post+=';\n'+json.dumps(DAILY)+'.forEach(function(c){var g=__t.d(c[1],c[0]);print(c[0]+"年 日額"+c[1]+"円\\t"+(g===c[2]?"OK":"NG "+g))});\n'
post+=json.dumps(MONTHLY)+'.forEach(function(c){var g=__t.m(c[1],c[2],c[3],c[0]);print(c[0]+"年 月額"+c[1]+"円・扶養"+c[3]+"人\\t"+(g===c[4]?"OK":"NG "+g))});'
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
