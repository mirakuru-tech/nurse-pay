# 読み取りルールのテスト（macOSの osascript が必要）: python3 tests/run_cases.py
# ダミーの書類テキスト（公的様式や各社の書き方を想定）から、項目が読めるかを確認する
import json,re,subprocess,sys
import os,tempfile
HERE=os.path.dirname(os.path.abspath(__file__))
S=tempfile.mkdtemp()+'/'
s=open(os.path.join(HERE,'..','index.html'),encoding='utf8').read()
js=re.search(r'<script>([\s\S]*)</script>',s).group(1).replace('/* 初期化 */','window.__t={p:parseDoc};/* 初期化 */')
pre='''var els={};function mk(){return {value:"",style:{},hidden:false,options:[],addEventListener(){},setAttribute(){},querySelectorAll(){return []},firstElementChild:{style:{}}}}
var document={getElementById:function(i){return els[i]||(els[i]=mk())},querySelectorAll:function(){return []},head:{}};
var localStorage={getItem:function(){return null},setItem:function(){}};var window=this;
'''
cases=json.load(open(os.path.join(HERE,'cases.json'),encoding='utf8'))
post='var C='+json.dumps(cases,ensure_ascii=False)+';\nfor(var i=0;i<C.length;i++){var r=__t.p(C[i][1]).out;print(C[i][0]+"\\t"+JSON.stringify({name:r.name,payType:r.payType,rate:r.rate,hours:r.hours,days:r.days,fare:r.fare,fareType:r.fareType}))}'
open(S+'tc.js','w').write(pre+js+post)
open(S+'runc.js','w').write('''ObjC.import("Foundation");
var s=ObjC.unwrap($.NSString.stringWithContentsOfFileEncodingError("%stc.js",4,null));
var out=[];function print(x){out.push(x)}
try{eval(s)}catch(e){out.push("ERR "+e)}
out.join("\\n")'''%S)
res=subprocess.run(['osascript','-l','JavaScript',S+'runc.js'],capture_output=True,text=True).stdout.strip().split('\n')
bad=0
for line,c in zip(res,cases):
    if '\t' not in line: print(line);continue
    cid,j=line.split('\t');got=json.loads(j);exp=c[2]
    diffs=[f"{k}: want {v!r} got {got.get(k)!r}" for k,v in exp.items() if got.get(k)!=v]
    # unexpected name when none expected
    if 'name' not in exp and got.get('name'):diffs.append(f"name: want none got {got['name']!r}")
    print(("OK   " if not diffs else "FAIL ")+cid, "; ".join(diffs)); bad+=bool(diffs)
print("failures:",bad,"/",len(cases))
