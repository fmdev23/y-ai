/* Conversation display and explicit research tools. */
let sidebarOpen=false, activeController=null, requestVersion=0, resetting=false, lastStatus='Đang hoạt động';
let retryTurn=null, caseReady;
const byId=id=>document.getElementById(id);
const newId=()=>Array.from(crypto.getRandomValues(new Uint8Array(16)), b=>b.toString(16).padStart(2,'0')).join('');
// sessionStorage survives reload; a duplicated tab may inherit its contents.
async function claimTab(){
  let id=sessionStorage.getItem('yai-tab') || newId();
  if(navigator.locks){
    while(!await new Promise((ready,reject)=>navigator.locks.request('yai-tab-'+id,{ifAvailable:true},lock=>{
      ready(Boolean(lock));
      if(lock)return new Promise(release=>window.addEventListener('pagehide',release,{once:true}));
    }).catch(reject)))id=newId();
  }else if(performance.getEntriesByType('navigation')[0]?.type!=='reload'){
    id=newId();
  }
  sessionStorage.setItem('yai-tab',id);
  return id;
}
let tabReady=claimTab();
window.addEventListener('pageshow',event=>{if(event.persisted)tabReady=claimTab();});
async function tabFetch(url,options={}){
  return fetch(url,{...options,headers:{...options.headers,'X-YAI-Tab':await tabReady}});
}
function escapeHTML(value) { return String(value??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#039;'}[c])); }
function renderMarkdown(text) {
  const inline=part=>escapeHTML(part).replace(/\[([^\]]+)\]\((https?:\/\/[^\s)]+)\)/g,'<a href="$2" target="_blank" rel="noopener noreferrer">$1</a>')
    .replace(/\*\*(.+?)\*\*/g,'<strong>$1</strong>').replace(/\n/g,'<br/>');
  // Blank lines split paragraphs; a lone --- is a divider.
  return String(text??'').split(/\n{2,}|(?:^|\n)(---)(?:\n|$)/).filter(part=>part&&part.trim())
    .map(part=>part==='---'?'<hr/>':'<p>'+inline(part)+'</p>').join('');
}
const calm=()=>Boolean(window.matchMedia?.('(prefers-reduced-motion: reduce)').matches);
// Màn mở đầu: chạm hoặc gõ phím là bỏ qua; xong rồi thì phần chào hiện ngay ở những lần làm mới sau.
(()=>{
  const root=document.documentElement;
  if(!root?.classList||root.classList.contains('intro-seen'))return;
  const done=()=>{root.classList.add('intro-done');document.removeEventListener('pointerdown',done,true);document.removeEventListener('keydown',done,true);};
  document.addEventListener('pointerdown',done,true);document.addEventListener('keydown',done,true);
  setTimeout(done,3800);
})();
function scrollToY(top,smooth){
  const box=byId('conversation');
  if(box.scrollTo)box.scrollTo({top,behavior:smooth&&!calm()?'smooth':'auto'});
  else box.scrollTop=top;
}
function scrollBottom(smooth=true){scrollToY(byId('conversation').scrollHeight,smooth);}
// A long reply is shown from its first line, so it is read top to bottom.
function reveal(row,role){
  const box=byId('conversation');
  if(role==='bot'&&row.offsetHeight>box.clientHeight-40&&row.getBoundingClientRect){
    scrollToY(box.scrollTop+row.getBoundingClientRect().top-box.getBoundingClientRect().top-8,true);
  }else scrollBottom();
}
function autoResize(el){el.style.height='auto';el.style.height=Math.min(el.scrollHeight,120)+'px';}
function handleKey(event){if(event.key==='Enter'&&!event.shiftKey&&!event.isComposing&&!window.matchMedia('(pointer: coarse)').matches){event.preventDefault();sendMessage();}}
function insertHint(text){byId('userInput').value=text;autoResize(byId('userInput'));byId('userInput').focus();closeSidebar();}
const welcome=byId('welcome');
function showWelcome(){
  if(!welcome)return;
  welcome.classList.add('again');
  byId('messages').replaceChildren(welcome);
  scrollToY(0,false);
}
function greet(){
  const hour=new Date().getHours();
  const hello=byId('welcomeHello');
  if(hello)hello.textContent=hour<5?'Khuya rồi bạn còn thức':hour<11?'Chào buổi sáng':hour<14?'Chào buổi trưa':hour<18?'Chào buổi chiều':'Chào buổi tối';
}
function toggleSidebar(){sidebarOpen?closeSidebar(true):openSidebar();}
function openSidebar(){
  sidebarOpen=true;
  byId('sidebar').classList.add('sidebar-open');
  byId('sidebarOverlay').classList.add('show');
  byId('sidebarToggleBtn').setAttribute('aria-expanded','true');
  byId('summaryBtn').focus({preventScroll:true});
}
function closeSidebar(restoreFocus=false){
  if(sidebarOpen&&restoreFocus)byId('sidebarToggleBtn').focus();
  sidebarOpen=false;
  byId('sidebar').classList.remove('sidebar-open');
  byId('sidebarOverlay').classList.remove('show');
  byId('sidebarToggleBtn').setAttribute('aria-expanded','false');
}
function toggleMini(){
  const collapsed=byId('sidebar').classList.toggle('sidebar-mini');
  byId('sidebarCollapseBtn').setAttribute('aria-expanded',String(!collapsed));
}
function setStatus(label){byId('statusText').textContent=label;}
function updateProcessing(data){
  if(!data?.response_provider)return;
  const labels={
    safety_rules:'Cần ưu tiên đánh giá y tế',
    knowledge_base:'Phản hồi theo dữ liệu tham khảo',
    local_diagnosis_model:'Nhận định từ mô hình nghiên cứu'
  };
  // Which service read the sentence is kept in the API data and the log, not put in front of the reader.
  lastStatus=data.diagnosis?.action==='same_day'?'Nên đi khám trong ngày':labels[data.response_provider]||'Đang lắng nghe bạn';
}
function updateSafety(data){
  if (!(data.safety?.urgent ?? data.urgent)){
    const review=data.safety?.review||[];
    if(review.length)lastStatus=review.some(item=>item.action==='same_day')?'Nên đi khám trong ngày':'Nên liên hệ cơ sở y tế';
    else if(data.safety?.other_person_review?.length)lastStatus=data.safety.other_person_review.some(item=>item.action==='same_day')?
      'Người được nhắc nên đi khám trong ngày':'Người được nhắc nên liên hệ cơ sở y tế';
    return false;
  }
  const other = Boolean(data.safety?.other_person_flags?.length);
  const self = Boolean(data.safety?.self_flags?.length) || !other;
  lastStatus = self && other ? 'Cảnh báo cho bạn và người được nhắc' :
    other ? 'Cảnh báo cho người được nhắc' : 'Cần ưu tiên đánh giá y tế';
  updateResults([]);
  updateFollowup(null);
  setStatus(lastStatus);
  return true;
}
// A reply that tells the reader to call 115 now looks urgent, even when the alert is about a relative.
const ALARM=/^\*\*(Gọi 115 (ngay|trước)|Đừng đợi|Đừng nằm chờ)|\*\*Ưu tiên an toàn/;
function appendMessage(role,text,{urgent=false,restoring=false}={}){
  urgent=urgent||(role==='bot'&&ALARM.test(text||''));
  welcome?.remove?.();
  const row=document.createElement('div');row.className=`msg-row ${role}-row msg-visible`+(restoring?'':' is-new')+(urgent?' is-urgent':'');
  const bubble=document.createElement('div');bubble.className=`bubble ${role}-bubble`;
  if(role==='bot')bubble.innerHTML=renderMarkdown(text);else bubble.textContent=text;
  row.appendChild(bubble);byId('messages').appendChild(row);
  if(restoring)scrollBottom(false);else reveal(row,role);
}
// Only what changed is redrawn, so the panel does not flicker after every reply.
const shown={};
function tags(id,items,prefix=''){
  const next=(items||[]).map(item=>prefix+item),before=shown[id]||[];
  if(next.join('\n')===before.join('\n'))return;
  shown[id]=next;
  byId(id).replaceChildren();
  for(const item of next){const span=document.createElement('span');span.className='sym-tag'+(before.includes(item)?'':' is-new');span.textContent=item;byId(id).appendChild(span);}
}
function updateNotes(){
  const count=['symptom-tags','denied-tags','resolved-tags','unknown-tags','reported-tags'].reduce((total,id)=>total+(shown[id]?.length||0),0);
  const badge=byId('noteCount');
  if(badge){badge.hidden=!count;badge.textContent=count;}
  const empty=byId('notesEmpty');
  if(empty)empty.hidden=Boolean(count||shown.results);
}
function updateFacts(meta){
  const present=meta.symptoms||[],denied=meta.denied||[],resolved=meta.resolved||[],unknown=meta.unknown||[];
  const cards=meta.complaint_cards||[];
  // A chip holds only the name; what was told about it goes in the list below.
  const other=cards.filter(card=>card.state==='present'||card.state==='unsure').map(card=>card.name+(card.state==='unsure'?' (chưa chắc)':''));
  tags('symptom-tags',present.concat(other),'Có: ');tags('denied-tags',denied,'Không: ');tags('resolved-tags',resolved,'Đã hết: ');tags('unknown-tags',unknown,'Chưa rõ: ');
  const details=byId('symptom-details');
  details.replaceChildren();
  for(const group of meta.symptom_details||[]){
    const heading=document.createElement('strong');
    heading.textContent=group.label+(group.state==='resolved'?' · Đã hết':'');
    const list=document.createElement('ul');
    for(const item of group.details){
      const line=document.createElement('li');
      line.textContent=item.label+' — '+item.value;
      list.appendChild(line);
    }
    const section=document.createElement('section');
    section.dataset.symptom=group.code;
    section.append(heading,list);
    details.appendChild(section);
  }
  for(const card of cards){
    if(!card.details.length&&card.state!=='resolved')continue;
    const heading=document.createElement('strong');
    heading.textContent=card.name+(card.state==='resolved'?' · Đã hết':'');
    const list=document.createElement('ul');
    for(const item of card.details){
      const line=document.createElement('li');
      const label=document.createElement('span');
      label.textContent=item.label+': ';
      line.append(label,item.value);
      list.appendChild(line);
    }
    const section=document.createElement('section');
    section.append(heading,list);
    details.appendChild(section);
  }
  const reports=(meta.reported_conditions||[]).map(item=>item.name+' · '+item.label);
  tags('reported-tags',reports);
  byId('reported-panel').hidden=!reports.length;
  byId('symptom-panel').style.display=other.length+present.length+denied.length+resolved.length+unknown.length?'block':'none';
  byId('symMiniBadge').textContent=present.length+other.length;
  updateNotes();
}
function updateResults(results){
  const families={respiratory:'Hô hấp',urinary:'Tiết niệu',digestive:'Tiêu hóa',head:'Đau đầu',allergy:'Da và dị ứng',systemic:'Toàn thân'};
  const signature=results?.length?JSON.stringify(results):'';
  if(signature===(shown.results||''))return;
  shown.results=signature;
  byId('result-cards').replaceChildren();byId('resMiniConf').textContent='—';
  byId('result-panel').style.display=results?.length?'block':'none';
  updateNotes();
  for(const result of results||[]){
    const priority=result.severity==='high';
    const card=document.createElement('div');card.className=(priority?'result-card result-top':'result-card')+' is-new';card.setAttribute('role','listitem');
    const group=document.createElement('small');group.className='result-group';group.textContent=families[result.family]||'';
    const title=document.createElement('strong');title.textContent=result.name_vi;
    const score=document.createElement('p');score.textContent=priority?'Nên đi khám trong ngày':'Khả năng cần xem xét, chưa phải chẩn đoán';
    const signs=document.createElement('p');
    const signLabel=result.score_type==='research_model_rank'?'Dữ kiện đã dùng: ':'Đã khớp: ';
    signs.textContent=(result.supporting_names||[]).length?signLabel+result.supporting_names.join(', '):'';
    if(group.textContent)card.append(group);
    card.append(title,score,signs);
    if(result.missing_names?.length){const missing=document.createElement('p');missing.textContent='Cần bổ sung: '+result.missing_names.join(', ');card.append(missing);}
    byId('result-cards').appendChild(card);
  }
  if(results?.length)byId('resMiniConf').textContent=String(results.length);
}
let stageTimers=[];
function loading(on){
  stageTimers.forEach(clearTimeout);stageTimers=[];
  byId('aiLoadingCard').classList.toggle('visible',on);byId('stageLabel').textContent='Đang đọc lời bạn kể';
  if(!on)return;
  stageTimers=[[3000,'Đang đối chiếu với nguồn'],[6500,'Sắp xong rồi']]
    .map(([wait,label])=>setTimeout(()=>{byId('stageLabel').textContent=label;},wait));
  scrollBottom();
}
async function resetChat(){
  if(resetting)return;
  resetting=true;
  const version=++requestVersion;
  activeController?.abort();activeController=null;
  byId('sendBtn').disabled=true;setStatus('Đang làm mới');
  try{
    await caseReady;
    const res=await tabFetch('/api/reset',{method:'POST'});if(!res.ok)throw new Error();
    if(version!==requestVersion)return;
    retryTurn=null;
    byId('messages').replaceChildren();byId('userInput').value='';autoResize(byId('userInput'));updateFacts({});updateResults([]);updateFollowup(null);
    greet();showWelcome();loading(false);closeSidebar();lastStatus='Đang hoạt động';setStatus(lastStatus);
  }catch(_){
    if(version===requestVersion){appendMessage('bot','Không làm mới được phiên. Vui lòng thử lại.');setStatus('Chưa làm mới được phiên');}
  }finally{
    resetting=false;
    if(version===requestVersion){byId('sendBtn').disabled=false;loading(false);}
  }
}
async function sendMessage(){
  const text=byId('userInput').value.trim();if(!text||byId('sendBtn').disabled)return;
  const isRetry=retryTurn?.text===text;
  const turnId=isRetry?retryTurn.id:newId();
  retryTurn={text,id:turnId};
  const version=++requestVersion;
  activeController?.abort();
  const controller = new AbortController();
  activeController = controller;
  let timedOut = false;
  let safetyActive = false;
  const deadline = setTimeout(() => {
    timedOut = true;
    controller.abort();
  }, 10000);
  function restoreDraft(){
    const input=byId('userInput');
    if(!input.value){input.value=text;autoResize(input);}
  }
  byId('userInput').value='';autoResize(byId('userInput'));byId('sendBtn').disabled=true;
  if(!isRetry)appendMessage('user',text);
  loading(true);setStatus('Đang xử lý');
  const accept=data=>{
    if(version!==requestVersion)return;
    if(data.type==='meta'){
      updateFacts(data);updateProcessing(data.processing);
      safetyActive=updateSafety(data);
      if(!safetyActive)updateFollowup('pending_question' in data ? data.pending_question : data.followup,data.dialogue);
    }
    if(data.type==='text'){loading(false);appendMessage('bot',data.content,{urgent:safetyActive});}
    if(data.type==='done'&&!safetyActive)updateResults(data.results||[]);
  };
  try{
    await caseReady;
    const message={message:text,turn_id:turnId};
    const response=await tabFetch('/api/chat',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(message),signal:controller.signal});
    if(response.headers.get('content-type')?.includes('text/event-stream')){
      const reader=response.body.getReader(),decoder=new TextDecoder();let buffer='';
      let completed = false;
      while(true){const {value,done}=await reader.read();buffer+=decoder.decode(value||new Uint8Array(),{stream:!done});
        const blocks=buffer.split('\n\n');buffer=blocks.pop()||'';
        for (const block of blocks) {
          const line = block.split('\n').find(event => event.startsWith('data: '));
          if (!line) continue;
          const data = JSON.parse(line.slice(6));
          accept(data);
          if (data.type === 'done') completed = true;
        }
        if(done)break;
      }
      if (!completed) throw new Error('Incomplete chat response');
    }else{
      const data=await response.json();if(version!==requestVersion)return;
      if(!response.ok){
        if(['duplicate_turn','session_reset','concurrent_turn'].includes(data.error)){
          await restoreCase(data.error==='session_reset');
          if(version!==requestVersion)return;
          retryTurn=null;
          if(data.error!=='duplicate_turn'){restoreDraft();appendMessage('bot',data.reply);}
        }else{
          restoreDraft();
          appendMessage('bot',data.reply||'Yêu cầu chưa thực hiện được. Vui lòng thử lại.');
        }
        return;
      }
      if(data.intent==='reset'){byId('messages').replaceChildren();updateFacts({});updateResults([]);updateFollowup(null);lastStatus='Đang hoạt động';}
      updateProcessing(data.processing);
      const urgent=updateSafety(data);
      if(data.reply){loading(false);appendMessage('bot',data.reply,{urgent});}
      if(data.intent!=='greeting'&&data.intent!=='help'){
        updateFacts(data);if(!urgent)updateFollowup(data.pending_question??data.followup??null,data.dialogue);
      }
      if(!urgent)updateResults(data.results||[]);
    }
    if(version===requestVersion){
      retryTurn=null;
      if(isRetry)await restoreCase();
    }
  } catch (error) {
    if (version === requestVersion) {
      restoreDraft();
      if (timedOut) appendMessage('bot', 'Chưa nhận được phản hồi sau 10 giây. Bạn có thể gửi lại.');
      else if (error.name !== 'AbortError') appendMessage('bot', 'Kết nối bị gián đoạn. Bạn có thể gửi lại.');
    }
  } finally {
    clearTimeout(deadline);
    if (version === requestVersion) {
      loading(false);
      setStatus(lastStatus);
      byId('sendBtn').disabled = false;
      activeController = null;
    }
  }
}
async function requestJSON(url,data,headers={}){
  const options=data===undefined?{headers}:{method:'POST',headers:{'Content-Type':'application/json',...headers},body:JSON.stringify(data)};
  const response=await tabFetch(url,options);const result=await response.json();if(!response.ok)throw new Error(result.reply||result.error||'Yêu cầu không thành công');return result;
}
byId('sidebarOverlay').addEventListener('click',()=>closeSidebar(true));
document.addEventListener('keydown',event=>{if(event.key==='Escape'&&sidebarOpen)closeSidebar(true);});
greet();
document.querySelectorAll?.('.starter').forEach(button=>button.addEventListener('click',()=>insertHint(button.dataset.hint)));
// iOS keeps the layout height when the keyboard opens; follow the visible area instead.
if(window.visualViewport){
  const fit=()=>{
    document.documentElement.style.setProperty('--vvh',window.visualViewport.height+'px');
    window.scrollTo(0,0);
  };
  window.visualViewport.addEventListener('resize',fit);
}
function updateFollowup(question,dialogue){
  if(dialogue?.pending_paused)question=null;
  byId('followupPanel').hidden=question?.kind!=='differential';
  byId('followupText').textContent=question?.text||'';
  byId('followupReason').textContent=question?.reason||'';
}
async function restoreCase(replaceEmpty=false){
  if(resetting)return;
  const version=requestVersion;
  try{
    const data=await requestJSON('/api/case');if(version!==requestVersion||resetting)return;
    updateFacts(data);updateProcessing(data.processing);
    if(!updateSafety(data)){updateResults(data.results||[]);updateFollowup(data.followup,data.dialogue);}
    setStatus(lastStatus);
    if(data.messages?.length){byId('messages').replaceChildren();for(const message of data.messages)appendMessage(message.role==='user'?'user':'bot',message.content,{restoring:true});}
    else if(replaceEmpty){byId('messages').replaceChildren();showWelcome();}
    if(data.urgent)appendMessage('bot','Phiên trước có cảnh báo cần ưu tiên đánh giá y tế. Nếu dấu hiệu vẫn đang xảy ra, không chờ kết quả đối chiếu của ứng dụng.',{urgent:true,restoring:true});
  }
  catch(_){if(version===requestVersion)setStatus('Chưa tải được phiên. Bạn có thể thử làm mới.');}
}
async function downloadSummary(){
  try{const data=await requestJSON('/api/case');const blob=new Blob([data.summary_text],{type:'text/plain;charset=utf-8'});const url=URL.createObjectURL(blob);const link=document.createElement('a');link.href=url;link.download='Tom_tat_phien_Y_AI.txt';link.click();URL.revokeObjectURL(url);}
  catch(_){appendMessage('bot','Chưa tải được tóm tắt. Vui lòng thử lại.');}
}
byId('summaryBtn').addEventListener('click',downloadSummary);
async function openPharmacy(){
  let data;
  try{await caseReady;data=await requestJSON('/api/pharmacy');}
  catch(_){appendMessage('bot','Chưa tạo được phiếu. Vui lòng thử lại.');return;}
  const warning=data.urgent?'Phiên này có dấu hiệu cần cấp cứu. Đừng tự mua thuốc: gọi 115 hoặc đến cấp cứu, rồi đưa phiếu này cho nhân viên y tế.'
    :data.same_day?'Tình trạng bạn kể nên được khám trong ngày, đừng chỉ mua thuốc rồi chờ.':'';
  byId('pharmacyWarning').textContent=warning;byId('pharmacyWarning').hidden=!warning;
  byId('pharmacyText').textContent=data.text||'Chưa có gì để ghi vào phiếu. Bạn kể trong ô chat: đang khó chịu gì, từ khi nào, rồi mở lại.';
  byId('pharmacyMissing').textContent=data.missing?.length?'Còn thiếu: '+data.missing.join(', ').toLowerCase()+'. Bạn nhắn thêm trong ô chat hoặc nói trực tiếp với dược sĩ.':'';
  byId('pharmacyMissing').hidden=!data.missing?.length;
  byId('pharmacyAdvice').textContent=(data.advice||'').replace(/\*\*/g,'');
  byId('pharmacyCopy').hidden=!data.text;byId('pharmacyCopy').textContent='Sao chép';
  closeSidebar();byId('pharmacyDialog').showModal();byId('pharmacyDialog').scrollTop=0;
}
async function copyPharmacy(){
  try{await navigator.clipboard.writeText(byId('pharmacyText').textContent);byId('pharmacyCopy').textContent='Đã sao chép';}
  catch(_){byId('pharmacyCopy').textContent='Không sao chép được';}
}
byId('pharmacyBtn')?.addEventListener('click',openPharmacy);
byId('pharmacyCopy')?.addEventListener('click',copyPharmacy);
byId('pharmacyClose')?.addEventListener('click',()=>byId('pharmacyDialog').close());
// A click on the dimmed backdrop closes the slip; a click inside it, padding included, does not.
byId('pharmacyDialog')?.addEventListener('click',event=>{
  const box=event.currentTarget.getBoundingClientRect();
  const outside=event.clientX<box.left||event.clientX>box.right||event.clientY<box.top||event.clientY>box.bottom;
  if(event.target===event.currentTarget&&outside)event.currentTarget.close();
});
if(typeof document.querySelectorAll==='function')document.querySelectorAll('[data-answer]').forEach(button=>button.addEventListener('click',()=>insertAnswer(button.dataset.answer)));
function insertAnswer(answer){byId('userInput').value=answer;sendMessage();}
caseReady=restoreCase();
window.addEventListener('pageshow',event=>{if(event.persisted)caseReady=restoreCase();});
