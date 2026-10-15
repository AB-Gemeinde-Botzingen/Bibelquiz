'use strict';
const $ = id => document.getElementById(id);
let categories = JSON.parse($('wheel-svg').dataset.categories);
let screen = 'home', mode = null, game = null, busy = false, spinning = false;
let lastTouch = Date.now(), generation = 0, rotation = 0, results = [], wheelDelay;
const csrf = document.querySelector('meta[name="csrf-token"]').content;
async function api(path, body = {}) {
  const response = await fetch(path, {method:'POST',headers:{'Content-Type':'application/json','X-CSRF-Token':csrf},body:JSON.stringify(body)});
  const data = await response.json();
  if (!response.ok) throw new Error(data.error || 'Bitte erneut versuchen.');
  return data;
}
function showError(message) { $('error-text').textContent = message; $('error').hidden = false; }
function show(name) {
  document.querySelectorAll('.screen').forEach(el => el.hidden = el.id !== name);
  screen = name;
  $('home-button').hidden = name === 'home';
  document.querySelector('.station-label').hidden = name !== 'home';
  $('main').focus({preventScroll:true});
  window.scrollTo(0,0);
  lastTouch = Date.now();
}
function home() {
  restoreWheelGesture();
  generation++;
  clearTimeout(wheelDelay);
  spinning = false; busy = false; game = null; results = [];
  $('spin').disabled = false;
  $('spin').textContent = 'Glücksrad drehen ↗';
  $('wheel-category').textContent = 'Dein Thema wartet auf dich.';
  $('error').hidden = true;
  show('home');
  api('/api/reset').catch(() => {});
}
$('brand-home').addEventListener('click',home);
$('home-button').addEventListener('click',home);
$('result-home').addEventListener('click',home);
$('dismiss-error').addEventListener('click',() => $('error').hidden = true);
$('choose-wheel').addEventListener('click',async () => {
  if(busy)return;
  busy=true;
  const current=++generation;
  try {
    const response=await fetch('/api/categories');
    if(!response.ok)throw new Error('Die Kategorien konnten nicht geladen werden.');
    const updated=await response.json();
    if(current!==generation)return;
    categories=updated;buildWheel();mode='wheel';show('wheel');
  } catch(e) {if(current===generation)showError(e.message);}
  finally {if(current===generation)busy=false;}
});
$('choose-quiz').addEventListener('click',() => {mode='quiz';show('levels');});
$('play-again').addEventListener('click',() => show('levels'));
document.querySelectorAll('[data-level]').forEach(button => button.addEventListener('click',() => startQuiz(button.dataset.level)));
async function startQuiz(difficulty) {
  if (busy) return;
  busy = true;
  const current = ++generation;
  document.querySelectorAll('[data-level]').forEach(b => b.disabled = true);
  try {
    const data = await api('/api/start',{mode:'quiz',difficulty});
    if (current !== generation) return;
    mode='quiz'; game=data; results=[]; renderQuestion();
  } catch (e) { if (current === generation) showError(e.message); }
  finally { if (current === generation) busy = false; document.querySelectorAll('[data-level]').forEach(b => b.disabled = false); }
}
function buildWheel() {
  const ns='http://www.w3.org/2000/svg', disc=$('wheel-disc');
  const colors=['#96adcb','#d2ccbe','#cad6e5','#f4f2ef','#c0cfe1','#e8caca'];
  disc.replaceChildren();
  const step=360/categories.length;
  const labelWidth=Math.max(8,Math.min(160,2*125*Math.sin(Math.min(step,90)*Math.PI/360)-12));
  const point=angle => [300+280*Math.cos(angle*Math.PI/180),300+280*Math.sin(angle*Math.PI/180)];
  categories.forEach((_,i) => {
    const a=point(-90+i*step), b=point(-90+(i+1)*step);
    const path=document.createElementNS(ns,'path');
    path.setAttribute('d',`M300 300 L${a[0]} ${a[1]} A280 280 0 0 1 ${b[0]} ${b[1]} Z`);
    path.setAttribute('fill',colors[i%colors.length]);path.setAttribute('stroke','#ffffff');path.setAttribute('stroke-width','3');disc.append(path);
    const group=document.createElementNS(ns,'g');
    group.setAttribute('transform',`translate(300 300) rotate(${i*step+step/2})`);
    const label=document.createElementNS(ns,'foreignObject');
    label.setAttribute('x',String(-labelWidth/2));label.setAttribute('y','-252.5');
    label.setAttribute('width',String(labelWidth));label.setAttribute('height','125');
    const box=document.createElementNS('http://www.w3.org/1999/xhtml','div');
    box.className='wheel-label';box.setAttribute('lang','de');
    const text=document.createElementNS('http://www.w3.org/1999/xhtml','span');
    text.textContent=categories[i];box.append(text);label.append(box);
    const title=document.createElementNS(ns,'title');title.textContent=categories[i];
    group.append(title,label);disc.append(group);
    // Erst nach dem Einfügen messen: Der Browser trennt nach deutschen Regeln.
    for(let size=20;size>=2;size-=0.5){
      box.style.fontSize=`${size}px`;
      if(text.offsetHeight<=125 && box.scrollWidth<=Math.ceil(labelWidth))break;
    }
  });
  const rim=document.createElementNS(ns,'circle');rim.setAttribute('cx','300');rim.setAttribute('cy','300');rim.setAttribute('r','283');rim.setAttribute('fill','none');rim.setAttribute('stroke','#003b73');rim.setAttribute('stroke-width','9');disc.append(rim);
}
function wheelTarget(index, current, direction = 1) {
  // Segment i liegt von i*step bis (i+1)*step Grad im Uhrzeigersinn ab oben.
  // Die Mitte landet bei 0 Grad, also genau unter dem oberen Zeiger.
  const step=360/categories.length;
  const target=(360-(index*step+step/2))%360;
  const normalized=((current%360)+360)%360;
  return direction < 0
    ? current-360*5-((normalized-target+360)%360)
    : current+360*5+((target-normalized+360)%360);
}
const reducedMotion=window.matchMedia('(prefers-reduced-motion: reduce)');
function animateWheel(target) {
  return new Promise(resolve => {
    const disc=$('wheel-disc');
    let timer;
    const finish=event => {
      if(event && event.propertyName !== 'transform') return;
      clearTimeout(timer);disc.removeEventListener('transitionend',finish);resolve();
    };
    disc.addEventListener('transitionend',finish);
    timer=setTimeout(finish,reducedMotion.matches?350:5100);
    disc.style.transform=`rotate(${target}deg)`;
  });
}
async function spinWheel(direction = 1) {
  if (busy || spinning) return;
  const current=++generation;
  busy=true;spinning=true;$('spin').disabled=true;$('spin').textContent='Das Rad dreht sich …';$('wheel-category').textContent='Wohin führt deine Reise?';
  try {
    const data=await api('/api/start',{mode:'wheel'});
    if(current !== generation) return;
    categories=data.categories;buildWheel();
    mode='wheel';game=data;
    rotation=wheelTarget(categories.indexOf(data.category),rotation,direction);
    await animateWheel(rotation);
    if(current !== generation) return;
    $('wheel-category').textContent=data.category;
    $('spin').textContent='Dein Thema: '+data.category;
    wheelDelay=setTimeout(() => {
      if(current !== generation) return;
      spinning=false;busy=false;lastTouch=Date.now();renderQuestion();
      $('spin').disabled=false;$('spin').textContent='Glücksrad drehen ↗';
    },900);
  } catch(e) {
    if(current !== generation) return;
    spinning=false;busy=false;lastTouch=Date.now();$('spin').disabled=false;$('spin').textContent='Glücksrad drehen ↗';$('wheel-category').textContent='Bereit für einen neuen Dreh.';showError(e.message);
  }

}
$('spin').addEventListener('click',() => spinWheel());

// Das Rad folgt dem Finger. Erst eine bewusste Wischgeste startet eine Runde.
let wheelGesture = null;
const wheelSurface = $('wheel-svg');
function fingerAngle(event, gesture) {
  return Math.atan2(event.clientY-gesture.cy,event.clientX-gesture.cx)*180/Math.PI;
}
function restoreWheelGesture() {
  if (!wheelGesture) return;
  const gesture=wheelGesture;
  wheelGesture=null;
  $('wheel-disc').style.transition='none';
  $('wheel-disc').style.transform=`rotate(${rotation}deg)`;
  wheelSurface.classList.remove('dragging');
  if(wheelSurface.hasPointerCapture(gesture.id)) wheelSurface.releasePointerCapture(gesture.id);
  // Flush the drag transform before restoring the normal spin transition.
  wheelSurface.getBoundingClientRect();
  $('wheel-disc').style.removeProperty('transition');
}
wheelSurface.addEventListener('pointerdown',event => {
  if(screen!=='wheel'||busy||spinning||wheelGesture||!event.isPrimary||event.button!==0) return;
  const bounds=wheelSurface.getBoundingClientRect();
  const cx=bounds.left+bounds.width/2,cy=bounds.top+bounds.height/2;
  if(Math.hypot(event.clientX-cx,event.clientY-cy)<bounds.width*.09) return;
  wheelGesture={id:event.pointerId,cx,cy,startX:event.clientX,startY:event.clientY,delta:0,distance:0};
  wheelGesture.angle=fingerAngle(event,wheelGesture);
  wheelSurface.setPointerCapture(event.pointerId);
  wheelSurface.classList.add('dragging');
  $('wheel-disc').style.transition='none';
});
function moveWheel(event) {
  const gesture=wheelGesture;
  if(!gesture||event.pointerId!==gesture.id) return;
  const angle=fingerAngle(event,gesture);
  // Correct the wrap at -180/180 degrees for continuous motion in both directions.
  const delta=((angle-gesture.angle+540)%360)-180;
  if(Math.hypot(event.clientX-gesture.cx,event.clientY-gesture.cy)>=wheelSurface.getBoundingClientRect().width*.09) {
    gesture.delta+=delta;
    $('wheel-disc').style.transform=`rotate(${rotation+gesture.delta}deg)`;
  }
  gesture.angle=angle;
  gesture.distance=Math.max(gesture.distance,Math.hypot(event.clientX-gesture.startX,event.clientY-gesture.startY));
}
wheelSurface.addEventListener('pointermove',moveWheel);
wheelSurface.addEventListener('pointerup',event => {
  if(!wheelGesture||event.pointerId!==wheelGesture.id) return;
  moveWheel(event);
  const gesture=wheelGesture;
  const start=gesture.distance>=24&&Math.abs(gesture.delta)>=8;
  if(start) rotation+=gesture.delta;
  restoreWheelGesture();
  if(start) spinWheel(Math.sign(gesture.delta));
});
wheelSurface.addEventListener('pointercancel',restoreWheelGesture);
wheelSurface.addEventListener('lostpointercapture',restoreWheelGesture);
function renderQuestion() {
  const q=game.question;
  $('question-label').textContent=mode==='quiz'?`${q.difficulty} · Frage ${game.number} von ${game.total}`:q.category;
  $('score').textContent=mode==='quiz'?`${game.score} Punkte`:'Glücksrad';
  $('question-text').textContent=q.question;
  $('progress').replaceChildren();
  for(let i=0;i<game.total;i++){const dot=document.createElement('span');dot.classList.toggle('active',i<game.number);$('progress').append(dot);}
  $('question').classList.remove('answered');
  $('answers').replaceChildren();$('feedback').hidden=true;$('next').hidden=true;
  q.options.forEach((option,i) => {
    const button=document.createElement('button');button.className='answer';
    const marker=document.createElement('span');marker.className='answer-marker';marker.textContent=String.fromCharCode(65+i);
    const text=document.createElement('span');text.textContent=option;button.append(marker,text);
    button.addEventListener('click',() => answer(i));$('answers').append(button);
  });
  show('question');
}
async function answer(index) {
  if(busy)return;
  busy=true;const current=generation;
  const buttons=Array.from($('answers').children);buttons.forEach(b => b.disabled=true);
  try {
    const result=await api('/api/answer',{game_id:game.game_id,question_id:game.question.id,answer:index});
    if(current!==generation)return;
    buttons[result.correct_index].classList.add('correct');buttons[result.correct_index].firstChild.textContent='✓';
    if(!result.correct){buttons[index].classList.add('wrong');buttons[index].firstChild.textContent='×';}
    game.score=result.score;results.push(result.correct);
    if(mode==='quiz')$('score').textContent=`${result.score} Punkte`;
    $('feedback').classList.toggle('incorrect',!result.correct);
    $('feedback-heading').textContent=result.correct?'Richtig! Schön entdeckt.':'Eine neue Entdeckung für dich!';
    $('selected-answer').textContent='Deine Antwort: '+game.question.options[index];
    $('solution').textContent='Die richtige Antwort: '+result.solution;
    $('question').classList.add('answered');
    $('explanation').textContent=result.explanation;$('reference').textContent='Nachlesen: '+result.reference;
    $('feedback').hidden=false;$('next').hidden=false;
    $('next').textContent=mode==='wheel'?'Noch einmal drehen ↗':result.last?'Mein Ergebnis ↗':'Nächste Frage ↗';
    lastTouch=Date.now();
  } catch(e){if(current===generation){showError(e.message);buttons.forEach(b => b.disabled=false);}}
  finally {if(current===generation)busy=false;}
}
$('next').addEventListener('click',async () => {
  if(busy)return;
  if(mode==='wheel'){$('wheel-category').textContent='Was entdeckst du als Nächstes?';show('wheel');return;}
  busy=true;const current=generation;$('next').disabled=true;
  try {
    const data=await api('/api/next',{game_id:game.game_id});
    if(current!==generation)return;
    if(data.done){renderResult(data.score);}else{game={...data,game_id:game.game_id};renderQuestion();}
  }catch(e){if(current===generation)showError(e.message);}
  finally{if(current===generation)busy=false;$('next').disabled=false;}
});
function renderResult(score) {
  $('result-score').textContent=score;
  $('result-title').textContent=score>=400?'Großartig entdeckt!':score>=200?'Eine tolle Entdeckungsreise!':'Neugier ist ein guter Anfang!';
  $('result-message').textContent=score>=400?'Du kennst dich richtig gut aus. Es gibt trotzdem immer Neues zu entdecken.':score>=200?'Schon viel gewusst und Neues gelernt. Bleib neugierig!':'Jede Frage ist eine Chance, etwas Neues zu lernen. Schön, dass du dabei warst!';
  $('result-dots').replaceChildren();
  results.forEach(good => {const dot=document.createElement('span');dot.classList.toggle('good',good);dot.textContent=good?'✓':'✧';$('result-dots').append(dot);});
  show('result');
}
// Touch, Maus und Tastatur zählen als Interaktion; passive Zuschauer lösen nichts aus.
['pointerdown','pointermove','keydown','wheel'].forEach(type => document.addEventListener(type,() => lastTouch=Date.now(),{passive:true}));
setInterval(() => {if(screen!=='home'&&!spinning&&Date.now()-lastTouch>=90000)home();},1000);
const attractMessages=['Teste dein Bibelwissen!','Dreh das Glücksrad!','Große Geschichten warten auf dich.'];
let attractIndex=0;
setInterval(() => {if(screen==='home')$('attract-text').textContent=attractMessages[++attractIndex%attractMessages.length];},6000);
buildWheel();
