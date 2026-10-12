'use strict';
const $=id=>document.getElementById(id);
const csrf=document.querySelector('meta[name="csrf-token"]').content;
let questions=[],editing=null,working=false;
const categories=['Jesus','Bibelgeschichten','Menschen der Bibel','Schätzfragen','Wahr oder falsch?','Überraschung'];
const levels=['Entdecker','Kenner','Experte'];
function status(text,bad=false){$('admin-status').textContent=text;$('admin-status').classList.toggle('bad',bad);$('admin-status').hidden=false;}
async function api(path,method='GET',body){
  const response=await fetch(path,{method,headers:{'Content-Type':'application/json','X-CSRF-Token':csrf},...(body!==undefined?{body:JSON.stringify(body)}:{})});
  const data=await response.json();if(!response.ok){if(response.status===401){$('management').hidden=true;$('login-panel').hidden=false;}throw new Error(data.error||'Speichern nicht möglich.');}return data;
}
function choices(id,values){$(id).replaceChildren();values.forEach(value=>{const option=document.createElement('option');option.value=value;option.textContent=value;$(id).append(option);});}
choices('category',categories);choices('difficulty',levels);
function optionFields(values){
  const tf=$('type').value==='true_false';const count=tf?2:4;
  $('option-fields').replaceChildren();$('correct').replaceChildren();
  for(let i=0;i<count;i++){
    const label=document.createElement('label');label.textContent=`Antwort ${String.fromCharCode(65+i)}`;
    const input=document.createElement('input');input.id=`option-${i}`;input.required=true;input.maxLength=300;input.value=tf?['Wahr','Falsch'][i]:values?.[i]||'';input.readOnly=tf;label.append(input);$('option-fields').append(label);
    const option=document.createElement('option');option.value=String(i);option.textContent=`Antwort ${String.fromCharCode(65+i)}`;$('correct').append(option);
  }
}
$('type').addEventListener('change',()=>optionFields());
function edit(q=null){
  editing=q?.id||null;$('question-form').reset();$('qid').value=q?.id||'';
  $('editor-title').textContent=q?'Frage bearbeiten':'Neue Frage';
  if(q){$('category').value=q.category;$('difficulty').value=q.difficulty;$('type').value=q.type;}
  optionFields(q?.options);
  $('qtext').value=q?.question||'';$('correct').value=q?.correct??0;$('explanation').value=q?.explanation||'';$('reference').value=q?.reference||'';
}
function renderList(){
  const search=$('search').value.toLocaleLowerCase('de');$('catalog').replaceChildren();
  $('catalog-count').textContent=`${questions.length} Fragen im Katalog`;
  questions.filter(q=>[q.question,q.category,q.reference,q.difficulty].join(' ').toLocaleLowerCase('de').includes(search)).forEach(q=>{
    const row=document.createElement('div');row.className='admin-row';const text=document.createElement('div');text.textContent=q.question;
    const meta=document.createElement('small');meta.textContent=`${q.category} · ${q.difficulty} · ${q.reference}`;text.append(meta);
    const button=document.createElement('button');button.textContent='Bearbeiten';button.addEventListener('click',()=>{edit(q);$('editor-panel').scrollIntoView({behavior:'smooth',block:'start'});});
    const del=document.createElement('button');del.className='delete';del.textContent='Löschen';del.addEventListener('click',()=>remove(q));row.append(text,button,del);$('catalog').append(row);
  });
}
async function load(){questions=await api('/api/admin/questions');$('management').hidden=false;$('login-panel').hidden=true;renderList();}
$('login-form').addEventListener('submit',async event=>{event.preventDefault();if(working)return;working=true;try{await api('/api/admin/login','POST',{password:$('password').value});$('password').value='';await load();status('Angemeldet.');}catch(e){status(e.message,true);}finally{working=false;}});
$('logout').addEventListener('click',async()=>{try{await api('/api/admin/logout','POST',{});questions=[];$('management').hidden=true;$('login-panel').hidden=false;status('Abgemeldet.');}catch(e){status(e.message,true);}});
$('new-question').addEventListener('click',()=>{edit();$('qtext').focus();});$('cancel-edit').addEventListener('click',()=>edit());$('search').addEventListener('input',renderList);
$('question-form').addEventListener('submit',async event=>{
  event.preventDefault();if(working)return;working=true;
  const q={id:editing||'q-'+Date.now().toString(36)+'-'+Math.random().toString(36).slice(2,7),category:$('category').value,difficulty:$('difficulty').value,type:$('type').value,question:$('qtext').value.trim(),options:Array.from($('option-fields').querySelectorAll('input')).map(i=>i.value.trim()),correct:Number($('correct').value),explanation:$('explanation').value.trim(),reference:$('reference').value.trim()};
  try{await api('/api/admin/questions'+(editing?'?id='+encodeURIComponent(editing):''),'POST',q);await load();edit();status('Frage gespeichert.');}catch(e){status(e.message,true);}finally{working=false;}
});
async function remove(q){if(working||!confirm('Diese Frage löschen?\n\n'+q.question))return;working=true;try{await api('/api/admin/questions/'+encodeURIComponent(q.id),'DELETE');await load();if(editing===q.id)edit();status('Frage gelöscht.');}catch(e){status(e.message,true);}finally{working=false;}}
$('import-button').addEventListener('click',()=>$('import-file').click());
$('import-file').addEventListener('change',async()=>{
  const file=$('import-file').files[0];if(!file)return;
  if(working){$('import-file').value='';return;}
  if(file.size>2*1024*1024){status('Die Datei darf höchstens 2 MB groß sein.',true);$('import-file').value='';return;}
  working=true;
  try{const data=JSON.parse(await file.text());if(!confirm(`Gesamten Katalog durch ${Array.isArray(data)?data.length:'diese'} Fragen ersetzen?\nExportiere vorher eine Sicherung.`))return;await api('/api/admin/import','POST',data);await load();edit();status('Katalog importiert.');}catch(e){status(e.message,true);}finally{working=false;$('import-file').value='';}
});
edit();load().catch(()=>{});
