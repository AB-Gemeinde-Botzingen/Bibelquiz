'use strict';
const $=id=>document.getElementById(id);
let questions=[],editing=null,working=false;
let categories=[];
const levels=['Entdecker','Kenner','Experte'];
function status(text,bad=false){$('admin-status').textContent=text;$('admin-status').classList.toggle('bad',bad);$('admin-status').hidden=false;}
async function api(path,method='GET',body){
  const {response, data} = await sessionRequest(path, method, body);
  if (!response.ok) {
    if (response.status === 401) {
      $('management').hidden = true;
      $('login-panel').hidden = false;
      if (path !== '/api/admin/login') throw new Error('Bitte erneut anmelden und den Vorgang wiederholen.');
    }
    throw new Error(data.error || 'Speichern nicht möglich.');
  }
  return data;
}
function choices(id,values){$(id).replaceChildren();values.forEach(value=>{const option=document.createElement('option');option.value=value;option.textContent=value;$(id).append(option);});}
const logoInput = $('logo-file');
const logoPreview = $('logo-preview');
const logoUrl = logoPreview.getAttribute('src');
let savedLogoUrl = logoUrl;

function logoStatus(message, bad = false) {
  const notice = $('logo-status');
  notice.textContent = message;
  notice.classList.toggle('bad', bad);
  notice.hidden = !message;
  if (bad && $('management').hidden) status(message, true);
}

logoInput.addEventListener('change', () => {
  logoStatus('');
  logoPreview.src = savedLogoUrl;
  const file = logoInput.files[0];
  if (!file) return;
  if (file.size > 2 * 1024 * 1024) {
    logoInput.value = '';
    logoStatus('Das Logo darf höchstens 2 MB groß sein.', true);
    return;
  }
  const reader = new FileReader();
  reader.addEventListener('load', () => {
    if (logoInput.files[0] === file) logoPreview.src = reader.result;
  });
  reader.readAsDataURL(file);
});

async function updateLogo(method, file) {
  if (working) return;
  working = true;
  const controls = $('logo-form').querySelectorAll('input, button');
  controls.forEach(control => { control.disabled = true; });
  try {
    await api('/api/admin/logo', method, file);
    savedLogoUrl = `${logoUrl}?v=${Date.now()}`;
    logoInput.value = '';
    logoPreview.src = savedLogoUrl;
    document.querySelector('.brand .gemeinde-logo').src = savedLogoUrl;
    document.querySelector('link[rel="icon"]').href = savedLogoUrl;
    logoStatus(method === 'PUT' ? 'Logo gespeichert.' : 'Standardlogo wiederhergestellt.');
  } catch (error) {
    logoStatus(error.message, true);
  } finally {
    controls.forEach(control => { control.disabled = false; });
    working = false;
  }
}

$('logo-form').addEventListener('submit', event => {
  event.preventDefault();
  const file = logoInput.files[0];
  if (file) updateLogo('PUT', file);
});
$('reset-logo').addEventListener('click', () => {
  if (!working && confirm('Das mitgelieferte Standardlogo wiederherstellen?')) updateLogo('DELETE');
});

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
function renderCategories(){
  const selected=$('category').value;choices('category',categories);if(categories.includes(selected))$('category').value=selected;
  $('category-list').replaceChildren();
  categories.forEach(name=>{
    const row=document.createElement('div');row.className='admin-row';
    const label=document.createElement('div');label.textContent=name;
    const button=document.createElement('button');button.type='button';button.className='delete';button.textContent='Löschen';button.setAttribute('aria-label',`Kategorie ${name} löschen`);
    button.addEventListener('click',()=>removeCategory(name));row.append(label,button);$('category-list').append(row);
  });
}
function confirmCategoryQuestions(name,count){
  return new Promise(resolve=>{
    const dialog=document.createElement('dialog');dialog.className='category-delete-dialog';
    const title=document.createElement('h2');title.textContent='Fragen mitlöschen?';
    const message=document.createElement('p');message.textContent=`Die Kategorie „${name}“ enthält ${count} Frage(n). Sollen die Kategorie und diese Fragen endgültig gelöscht werden?`;
    const cancel=document.createElement('button');cancel.type='button';cancel.className='secondary';cancel.textContent='Abbrechen';
    const remove=document.createElement('button');remove.type='button';remove.className='primary';remove.textContent='Kategorie und Fragen löschen';
    const finish=value=>{dialog.close();dialog.remove();resolve(value);};
    cancel.addEventListener('click',()=>finish(false));remove.addEventListener('click',()=>finish(true));
    dialog.addEventListener('cancel',event=>{event.preventDefault();finish(false);});
    dialog.append(title,message,cancel,remove);document.body.append(dialog);dialog.showModal();cancel.focus();
  });
}
async function removeCategory(name){
  if(working||!confirm(`Kategorie „${name}“ löschen?`))return;
  working=true;
  try{
    const currentQuestions=await api('/api/admin/questions');
    const count=currentQuestions.filter(q=>q.category===name).length;
    if(count && !await confirmCategoryQuestions(name,count))return;
    const data=await api('/api/admin/categories','DELETE',{name,delete_questions:count>0});
    await load();
    if(editing && !questions.some(q=>q.id===editing))edit();
    status(`Kategorie gelöscht.${data.deleted_questions?` ${data.deleted_questions} Frage(n) mitgelöscht.`:''}`);
  }
  catch(e){status(e.message,true);}finally{working=false;}
}
async function load(){[questions,categories]=await Promise.all([api('/api/admin/questions'),api('/api/admin/categories')]);renderCategories();$('management').hidden=false;$('login-panel').hidden=true;renderList();}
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

$('category-form').addEventListener('submit',async event=>{
  event.preventDefault();if(working)return;working=true;
  try{const data=await api('/api/admin/categories','POST',{name:$('category-name').value});categories=data.categories;renderCategories();$('category').value=data.name;$('category-form').reset();status('Kategorie angelegt. Du kannst jetzt eine Frage dazu speichern.');}
  catch(e){status(e.message,true);}finally{working=false;}
});
