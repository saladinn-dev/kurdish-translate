#!/usr/bin/env python3
"""Build docs/index.html (GitHub Pages) from website/index.html design +
phrase/correction/Gorani data parsed (ast, not imported) from
bot/kurdish_core.py. Run: python3 build_static.py"""
import ast, json, os, re

ROOT = os.path.dirname(os.path.abspath(__file__))

def literal_assignments(path, names):
    tree = ast.parse(open(path, encoding="utf-8").read())
    out = {}
    for node in tree.body:
        if isinstance(node, ast.Assign) and len(node.targets) == 1 \
                and isinstance(node.targets[0], ast.Name) \
                and node.targets[0].id in names:
            try:
                out[node.targets[0].id] = ast.literal_eval(node.value)
            except Exception:
                pass
    return out

data = literal_assignments(os.path.join(ROOT, "bot", "kurdish_core.py"),
                           {"LANGUAGES", "MISSPELLINGS", "_PHRASE_ROWS",
                            "GORANI_ROWS", "CORE_PHRASES", "IDIOM_ROWS"})
# Valid words audited out of MISSPELLINGS in kurdish_core.py must not
# reappear in the static site (AST parse sees the raw dict).
_src = open(os.path.join(ROOT, "bot", "kurdish_core.py"), encoding="utf-8").read()
_m = re.search(r'_VALID_NOT_MISSPELLINGS = set\("""(.*?)"""\.split\(\)\)', _src, re.S)
_valid = set(_m.group(1).split()) if _m else set()
# Cycle-1 audit removals + protected whitelist must also stay out.
for _name in ("_AUDIT_REMOVED", "_PROTECTED_PRONOUNS",
              "_PROTECTED_PARTICLES", "_PROTECTED_VERBS",
              "_PROTECTED_NOUNS_ADJ", "_VALID_EXTRA"):
    _mm = re.search(_name + r' = (?:set\()?(?:"""(.*?)"""|"(.*?)")',
                    _src, re.S)
    if _mm:
        _valid |= set((_mm.group(1) or _mm.group(2)).split())
_valid |= {k for k in data.get("MISSPELLINGS", {}) if " " in k}
langs = [[c, v[0], v[3]] for c, v in data["LANGUAGES"].items()]
payload = {
    "languages": langs,
    "phrases": data.get("_PHRASE_ROWS", []),
    "misspellings": {k: v for k, v in data.get("MISSPELLINGS", {}).items()
                     if k != v and k not in _valid},
    "gorani": data.get("GORANI_ROWS", []),
    "core": data.get("CORE_PHRASES", {}),
    "idioms": data.get("IDIOM_ROWS", []),
}
html = open(os.path.join(ROOT, "website", "index.html"), encoding="utf-8").read()
head = html.split("<script>")[0]
# Public-site copy tweaks (41 incl. Gorani)
head = head.replace("٤٠ زمانی تر", "٤١ زمان و زاراوە")
head = head.replace("کوردی سۆرانی و ٤٠ زمانی تر", "کوردی سۆرانی، گۆرانی و زمانەکانی تر")
head = head.replace("<strong>٤٠ زمان</strong>", "<strong>٤١ زمان و زاراوە</strong>")
script = r"""
"use strict";
const DATA = __DATA__;
const LANGUAGES = DATA.languages.map(([code,name,api])=>[code,name]);
const API_CODES = {}; DATA.languages.forEach(([c,n,a])=>API_CODES[c]=a);
const RTL_LANGS = new Set(["ckb","gor","ar","fa","ur","ps","he"]);
const MAX_CHARS = 5000;
const PHRASE_LANGS = ["ckb","en","ar","fa","tr"];
const normChars = s => s.replace(/ي/g,"ی").replace(/ى/g,"ی").replace(/ك/g,"ک")
  .replace(/ة/g,"ە").replace(/ؤ/g,"ۆ").replace(/[ً-ٰٟ]/g,"");
const keyOf = s => normChars(s.toLowerCase())
  .replace(/[؟?!.،,؛;:«»"'()\[\]…\-–—]/g," ").replace(/\s+/g," ").trim();
const PHRASES = {};
for (const row of DATA.phrases) {
  const cells = PHRASE_LANGS.map((l,i)=>row[i].split("|").map(x=>x.trim()).filter(Boolean));
  PHRASE_LANGS.forEach((src,si)=>cells[si].forEach(alias=>{
    PHRASE_LANGS.forEach((tgt,ti)=>{ if(tgt!==src){
      const k=src+"|"+tgt+"|"+keyOf(alias);
      if(!(k in PHRASES)) PHRASES[k]=cells[ti][0];
    }});
  }));
}
const GORANI = {};
for (const [gor,ckb,en] of DATA.gorani) {
  const pairs=[[ "gor","ckb",gor,ckb],["ckb","gor",ckb,gor],
               ["gor","en",gor,en],["en","gor",en,gor]];
  for (const [s,t,a,v] of pairs){const k=s+"|"+t+"|"+keyOf(a);
    if(!(k in GORANI)) GORANI[k]=v;}
  // pivot through Sorani phrase rows for ar/fa/tr
  for (const tgt of ["ar","fa","tr"]) {
    const v=PHRASES["ckb|"+tgt+"|"+keyOf(ckb)];
    if(v) GORANI["gor|"+tgt+"|"+keyOf(gor)]=v;
    const back=PHRASES[tgt+"|ckb|"+keyOf(v||"")];
  }
  for (const src of ["ar","fa","tr"]) {
    // find an alias in src that maps to this Sorani phrase
    for (const row of DATA.phrases) {
      const si=PHRASE_LANGS.indexOf(src);
      if (keyOf(row[0].split("|")[0])===keyOf(ckb)) {
        GORANI[src+"|gor|"+keyOf(row[si].split("|")[0])]=gor;
      }
    }
  }
}

// Core phrases in all languages: concept columns across DATA.core
const CORE = {};
{
  const langs = Object.keys(DATA.core||{});
  const n = langs.length ? DATA.core[langs[0]].length : 0;
  for (let i=0;i<n;i++) for (const s of langs) {
    const a=(DATA.core[s][i]||"").trim(); if(!a) continue;
    for (const t of langs) {
      const v=(DATA.core[t][i]||"").trim(); if(!v||t===s) continue;
      const k=s+"|"+t+"|"+keyOf(a); if(!(k in CORE)) CORE[k]=v;
    }
  }
}
const IDIOMS={};
for(const [s,t,expr,meaning] of (DATA.idioms||[])){
  const k=s+"|"+t+"|"+keyOf(expr);
  if(!(k in IDIOMS))IDIOMS[k]=meaning;
}
function phraseLookup(text,src,tgt){
  const k=src+"|"+tgt+"|"+keyOf(text);
  let hit=IDIOMS[k]||PHRASES[k]||GORANI[k]||CORE[k];
  if(!hit){
    const parts=text.split(/[،,؛;]+/).map(x=>x.trim()).filter(Boolean);
    if(parts.length>1){
      const out=parts.map(x=>phraseLookup(x,src,tgt));
      if(out.every(Boolean))
        hit=out.map(x=>x.replace(/[؟?!.]+$/,""))
          .join(["ckb","gor","ar","fa","ur","ps"].includes(tgt)?"، ":", ");
    }
  }
  if(hit && (tgt==="en"||tgt==="tr")) hit=hit.charAt(0).toUpperCase()+hit.slice(1);
  return hit||null;
}
// Audit 2026-12-27 22:45: natural phrases (بە قوربانت, دەستت خۆش,
// سەرت مەیەشینە, لەم ساتەوە, بۆتەکە بپشکنە) were literalised inside
// long text. Protect known idioms longest-first, translate only the
// text around them, restore the natural meaning.
async function embeddedIdiomTranslate(text,src,tgt){
  const entries=(DATA.idioms||[]).filter(([s,t])=>s===src&&t===tgt)
    .map(([, ,expr,meaning])=>[expr,meaning])
    .sort((a,b)=>b[0].length-a[0].length);
  if(src==="ckb"&&tgt==="en"&&/(تێلێگرام|وەرگێڕان|ماڵپەڕ|وێبسایت|ئینتەرنێت|بۆتەکە|telegram|github)/i.test(text))
    entries.push(["بۆت","bot"]);  // tech context only; else بۆت = for you
  if(!entries.length) return null;
  const esc=x=>x.replace(/[.*+?^${}()|[\]\\]/g,"\\$&");
  let parts=[text],found=false;
  for(const [expr,meaning] of entries){
    const re=new RegExp("(?<!\\w)"+esc(expr)+"(?!\\w)","iu");
    const next=[];
    for(const part of parts){
      if(typeof part!=="string"){next.push(part);continue;}
      let rest=part,m;
      while((m=re.exec(rest))){
        found=true;
        if(m.index)next.push(rest.slice(0,m.index));
        next.push({meaning});
        rest=rest.slice(m.index+m[0].length);
      }
      if(rest)next.push(rest);
    }
    parts=next;
  }
  if(!found) return null;
  const out=[];
  for(const part of parts){
    if(typeof part!=="string"){out.push(part.meaning);continue;}
    const frag=part.trim();
    if(!frag) continue;
    if(!/[\p{L}]/u.test(frag)){out.push(frag);continue;}
    out.push(phraseLookup(frag,src,tgt)||await webTranslate(frag,src,tgt));
  }
  return out.join(" ").replace(/\s+([؟?!.،,؛:])/g,"$1").trim();
}
function correctSorani(text){
  let changed=false;
  const out=text.split(/(\s+)/).map(tok=>{
    const m=tok.match(/^([؟?!.،,؛:]*)(.*?)([؟?!.،,؛:]*)$/);
    if(!m||!m[2]) return tok;
    const fix=DATA.misspellings[m[2]]||DATA.misspellings[normChars(m[2])];
    if(fix && fix!==m[2]){changed=true;return m[1]+fix+m[3];}
    return tok;
  }).join("");
  return changed?out:null;
}
const SORANI_WORDS=new Set("سڵاو چۆنیت باشم سوپاس کوردستان ئەمڕۆ سبەی دوێنێ زۆر باشە دەبێت هەیە نییە من تۆ ئێمە لە بۆ کە".split(" "));
const PERSIAN_WORDS=new Set("سلام ممنون امروز فردا دیروز چطور است نیست برای این آن من تو ما شما خیلی خوب".split(" "));
const ARABIC_WORDS=new Set("مرحبا شكرا اليوم غدا أمس كيف ماذا في من إلى على هذا هذه قال".split(" "));
const GORANI_WORDS=new Set("وەشەنی چەنی باشەنی مەنی تۆنی ئێمەنی سپاس".split(" "));
function detect(text){
  const k=keyOf(text);
  for(const [gor] of DATA.gorani) if(keyOf(gor)===k) return "gor";
  const words=new Set(text.toLowerCase().match(/[^\s؟?!.،,؛:]+/g)||[]);
  const has=re=>re.test(text);
  if(has(/[\u0590-\u05FF]/))return "he";
  if(has(/[\u0530-\u058F]/))return "hy";
  if(has(/[\u1200-\u137F]/))return "am";
  if(has(/[\u0E00-\u0E7F]/))return "th";
  if(has(/[\uAC00-\uD7AF]/))return "ko";
  if(has(/[\u3040-\u30FF]/))return "ja";
  if(has(/[\u4E00-\u9FFF]/))return "zh";
  if(has(/[\u0900-\u097F]/))return "hi";
  if(has(/[\u0980-\u09FF]/))return "bn";
  if(has(/[\u0B80-\u0BFF]/))return "ta";
  if(has(/[\u0C00-\u0C7F]/))return "te";
  if(has(/[\u0370-\u03FF]/))return "el";
  if(has(/[\u0400-\u04FF]/))return has(/[іїєґ]/i)?"uk":"ru";
  if(has(/[\u0600-\u06FF]/)){
    if([...words].some(w=>GORANI_WORDS.has(w)))return "gor";
    let sor=[...text].filter(c=>"ڕڵێەۆڤ".includes(c)).length*3
      +[...words].filter(w=>SORANI_WORDS.has(w)||DATA.misspellings[w]).length*3;
    let fa=[...words].filter(w=>PERSIAN_WORDS.has(w)).length+(has(/[یک]/)?2:0);
    let ar=[...words].filter(w=>ARABIC_WORDS.has(w)).length+(has(/[يك]/)?2:0);
    if(sor===0&&fa===0&&ar===0)return "ar";
    return sor>=fa&&sor>=ar?"ckb":(fa>=ar?"fa":"ar");
  }
  const stop={en:"the and is are to of in for on with this it i you he she we they my your not hello thank".split(" "),
    tr:"ve bir bu ne için çok ben sen biz siz nasıl merhaba teşekkür bugün".split(" "),
    ku:"û ev ew ez tu em ji bo li ser çi çawa spas silav îro".split(" "),
    de:"der die das und ist zu von in für mit ich du wir nicht danke hallo".split(" "),
    fr:"le la les et est à de dans pour avec je tu nous merci bonjour".split(" "),
    es:"el la los y es a de en para con yo tú gracias hola".split(" ")};
  let best="en",bs=0;
  for(const [c,ws] of Object.entries(stop)){
    const s=ws.filter(w=>words.has(w)).length;
    if(s>bs){bs=s;best=c;}
  }
  if(has(/[şğ]/i)&&best==="en")best="tr";
  return best;
}
async function webTranslate(text,src,tgt){
  const chunks=[];let cur="";
  for(const part of text.split(/(?<=[.!؟?\n])\s+/)){
    if((cur+" "+part).length>450&&cur){chunks.push(cur);cur=part;}
    else cur=(cur+" "+part).trim();
  }
  if(cur)chunks.push(cur);
  const out=[];
  for(const chunk of chunks){
    const url="https://api.mymemory.translated.net/get?q="+encodeURIComponent(chunk)
      +"&langpair="+encodeURIComponent(API_CODES[src]+"|"+API_CODES[tgt]);
    const res=await fetch(url);
    const data=await res.json().catch(()=>({}));
    const t=data&&data.responseData&&data.responseData.translatedText;
    if(!res.ok||!t||/QUERY LENGTH LIMIT|INVALID|NO QUERY/i.test(t))
      throw new Error("خزمەتگوزاریی وەرگێڕانەکە ئێستا وەڵام ناداتەوە. دوای کەمێک دووبارە هەوڵ بدەرەوە، یان لە تێلێگرام بۆتەکە بەکاربهێنە.");
    out.push(t.trim());
  }
  return out.join(" ");
}
const sourceSel=document.getElementById("sourceLang"),targetSel=document.getElementById("targetLang"),
input=document.getElementById("inputText"),output=document.getElementById("outputText"),
detectedLabel=document.getElementById("detectedLabel"),correctionBox=document.getElementById("correctionBox"),
errorBox=document.getElementById("errorBox"),translateBtn=document.getElementById("translateBtn"),
translateLabel=document.getElementById("translateLabel"),copyBtn=document.getElementById("copyBtn"),
copyLabel=document.getElementById("copyLabel"),charCount=document.getElementById("charCount");
let lastDetected=null,lastTranslation="";
function fillSelect(sel,withAuto){
  if(withAuto){const o=document.createElement("option");o.value="auto";o.textContent="خۆکارانە ناسینەوە";sel.appendChild(o);}
  for(const [code,name] of LANGUAGES){const o=document.createElement("option");o.value=code;o.textContent=name;sel.appendChild(o);}
}
fillSelect(sourceSel,true);fillSelect(targetSel,false);
sourceSel.value="auto";targetSel.value="ckb";
const langName=c=>(LANGUAGES.find(l=>l[0]===c)||[])[1]||c;
const toSoraniDigits=n=>String(n).replace(/\d/g,d=>"٠١٢٣٤٥٦٧٨٩"[d]);
function syncInputDir(){
  const code=sourceSel.value;
  input.dir=code!=="auto"?(RTL_LANGS.has(code)?"rtl":"ltr")
    :(/[\u0600-\u06FF\u0590-\u05FF]/.test(input.value)||!input.value?"rtl":"ltr");
  input.style.textAlign=input.dir==="rtl"?"right":"left";
}
function updateCount(){charCount.textContent=toSoraniDigits(input.value.length)+" / "+toSoraniDigits(MAX_CHARS)+" پیت";}
input.addEventListener("input",()=>{updateCount();syncInputDir();});
sourceSel.addEventListener("change",syncInputDir);
updateCount();syncInputDir();
function setLoading(on){translateBtn.disabled=on;translateBtn.classList.toggle("loading",on);
  translateLabel.textContent=on?"خەریکی وەرگێڕانە…":"وەربگێڕە";}
function showError(m){errorBox.textContent=m;errorBox.classList.add("show");}
async function translate(){
  const text=input.value.trim();
  errorBox.classList.remove("show");
  correctionBox.classList.remove("show");correctionBox.textContent="";
  if(!text){showError("تکایە سەرەتا دەقێک بنووسە بۆ وەرگێڕان.");input.focus();return;}
  setLoading(true);
  try{
    const detected=detect(text);
    const src=sourceSel.value==="auto"?detected:sourceSel.value;
    let tgt=targetSel.value;
    if(tgt===src)tgt=src==="ckb"?"en":"ckb";
    let correction=null,toTranslate=text;
    if(src==="ckb"){correction=correctSorani(text);if(correction)toTranslate=correction;}
    // « » came back as ⁇ from web translation: normalise to " first.
    toTranslate=toTranslate.replace(/[«»“”]/g,'"');
    let result=phraseLookup(toTranslate,src,tgt);
    if(!result&&src!=="gor"&&tgt!=="gor")
      result=await embeddedIdiomTranslate(toTranslate,src,tgt);
    if(!result){
      if(src==="gor"||tgt==="gor"){
        result="ببوورە، هێشتا ئەم دەقە لە فەرهەنگی گۆرانی (هەورامی)دا نییە. دەستەواژەیەکی باو تاقی بکەرەوە، وەک «وەشەنی؟» یان «سپاس».";
      }else{
        result=await webTranslate(toTranslate,src,tgt);
        if(tgt==="ckb")result=normChars(result).replace(/سلاو/g,"سڵاو");
      }
    }
    lastDetected=detected;lastTranslation=result;
    output.textContent=result;output.classList.remove("empty");
    output.dir=RTL_LANGS.has(tgt)?"rtl":"ltr";
    output.style.textAlign=output.dir==="rtl"?"right":"left";
    detectedLabel.textContent="زمانی ناسراوە: "+langName(detected)+" ← "+langName(tgt);
    copyBtn.disabled=!result;copyLabel.textContent="کۆپی بکە";
    if(correction){
      correctionBox.textContent="مەبەستت ئەوە بوو؟ ";
      const btn=document.createElement("button");btn.type="button";
      btn.textContent="«"+correction+"»";
      btn.addEventListener("click",()=>{input.value=correction;updateCount();syncInputDir();translate();});
      correctionBox.appendChild(btn);correctionBox.classList.add("show");
    }
  }catch(err){showError(err.message||"پەیوەندی نەکرا. دووبارە هەوڵ بدەرەوە.");}
  finally{setLoading(false);}
}
translateBtn.addEventListener("click",translate);
input.addEventListener("keydown",e=>{if((e.ctrlKey||e.metaKey)&&e.key==="Enter")translate();});
document.getElementById("swapBtn").addEventListener("click",()=>{
  const src=sourceSel.value==="auto"?(lastDetected||"ckb"):sourceSel.value;
  const tgt=targetSel.value;sourceSel.value=tgt;targetSel.value=src;
  if(lastTranslation){input.value=lastTranslation;
    output.textContent="وەرگێڕانەکە لێرە دەردەکەوێت";output.classList.add("empty");
    output.dir="rtl";output.style.textAlign="center";lastTranslation="";
    copyBtn.disabled=true;detectedLabel.textContent="";correctionBox.classList.remove("show");}
  updateCount();syncInputDir();
});
document.getElementById("clearBtn").addEventListener("click",()=>{
  input.value="";lastTranslation="";lastDetected=null;
  output.textContent="وەرگێڕانەکە لێرە دەردەکەوێت";output.classList.add("empty");
  output.dir="rtl";output.style.textAlign="center";detectedLabel.textContent="";
  correctionBox.classList.remove("show");errorBox.classList.remove("show");
  copyBtn.disabled=true;updateCount();syncInputDir();input.focus();
});
copyBtn.addEventListener("click",async()=>{
  if(!lastTranslation)return;
  try{await navigator.clipboard.writeText(lastTranslation);}
  catch(_){const ta=document.createElement("textarea");ta.value=lastTranslation;
    document.body.appendChild(ta);ta.select();document.execCommand("copy");ta.remove();}
  copyLabel.textContent="کۆپی کرا";
  setTimeout(()=>{copyLabel.textContent="کۆپی بکە";},2000);
});
const EXAMPLES=[
  {label:"سلەو جۆنی",text:"سلەو جۆنی",target:"en"},
  {label:"Hello, how are you today?",text:"Hello, how are you today?",target:"ckb"},
  {label:"وەشەنی؟",text:"وەشەنی؟",target:"ckb"},
  {label:"مرحبا، كيف حالك اليوم؟",text:"مرحبا، كيف حالك اليوم؟",target:"ckb"}
];
const chipsBox=document.getElementById("exampleChips");
for(const ex of EXAMPLES){
  const chip=document.createElement("button");chip.type="button";chip.className="chip";
  chip.textContent=ex.label;
  chip.addEventListener("click",()=>{input.value=ex.text;sourceSel.value="auto";
    targetSel.value=ex.target;updateCount();syncInputDir();translate();});
  chipsBox.appendChild(chip);
}
</script>
</body>
</html>
"""
out = head + "<script>\nconst DATA_PLACEHOLDER=0;\n" + script.replace(
    "__DATA__", json.dumps(payload, ensure_ascii=False))
# remove placeholder line
out = out.replace("const DATA_PLACEHOLDER=0;\n", "")
os.makedirs(os.path.join(ROOT, "docs"), exist_ok=True)
with open(os.path.join(ROOT, "docs", "index.html"), "w", encoding="utf-8") as fh:
    fh.write(out)
print("docs/index.html bytes", len(out.encode()),
      "phrases", len(payload["phrases"]),
      "misspellings", len(payload["misspellings"]),
      "gorani", len(payload["gorani"]),
      "idioms", len(payload["idioms"]),
      "languages", len(payload["languages"]))
