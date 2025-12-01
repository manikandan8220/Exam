// static/js/exam_proctor.js
(function(){
  // helper
  function getCookie(name){
    let cookieValue = null;
    if (document.cookie && document.cookie !== '') {
      const cookies = document.cookie.split(';');
      for (let i=0;i<cookies.length;i++){
        const c = cookies[i].trim();
        if (c.startsWith(name+'=')){ cookieValue = decodeURIComponent(c.substring(name.length+1)); break; }
      }
    }
    return cookieValue;
  }
  const csrftoken = getCookie('csrftoken');

  // DOM refs
  const timerEl = document.getElementById('timer');
  const formEl = document.getElementById('examForm');
  const saveNowBtn = document.getElementById('saveNow');
  const answerInputs = document.querySelectorAll('.answer-input');
  const progressBar = document.getElementById('progressBar');
  const progressText = document.getElementById('progressText');
  const warningsEl = document.getElementById('warnings');
  const alertsList = document.getElementById('alerts');
  const proctorStatus = document.getElementById('proctorStatus');
  const video = document.getElementById('video');
  const canvas = document.getElementById('captureCanvas');
  const testBtn = document.getElementById('testSnapshot');
  const toggleCameraBtn = document.getElementById('toggleCamera');

  let totalQuestions = document.querySelectorAll('.question-block').length;
  let warnings = 0;
  let autosaveInterval = null;
  let snapshotInterval = null;
  let cameraStream = null;

  // Timer (auto submit)
  (function initTimer(){
    if (!timerEl) return;
    let remaining = parseInt(timerEl.dataset.minutes || 30) * 60;
    function tick(){
      const mm = String(Math.floor(remaining/60)).padStart(2,'0');
      const ss = String(remaining%60).padStart(2,'0');
      timerEl.textContent = `${mm}:${ss}`;
      if (remaining <= 0) {
        if (formEl) formEl.submit();
      }
      remaining--;
    }
    tick();
    setInterval(tick, 1000);
  })();

  // progress update
  function updateProgress(){
    const answered = document.querySelectorAll('.answer-input:checked').length;
    const pct = totalQuestions ? Math.round((answered/totalQuestions)*100) : 0;
    if (progressBar) progressBar.style.width = pct + '%';
    if (progressText) progressText.textContent = `${answered} / ${totalQuestions} attempted`;
    document.querySelectorAll('.question-block').forEach(block=>{
      const qid = block.id.split('_')[1];
      const sel = document.querySelector(`input[name="${qid}"]:checked`);
      if (sel) block.classList.add('attempted');
      else block.classList.remove('attempted');
      const status = document.getElementById('status_' + qid);
      if (status) status.textContent = sel ? 'Answered' : 'Not answered';
    });
  }
  updateProgress();

  // autosave single answer via AJAX
  async function autosaveAnswer(questionId, selected){
    try {
      await fetch('/exam-autosave/', {
        method: 'POST',
        headers: {'X-CSRFToken': csrftoken, 'Content-Type': 'application/json'},
        body: JSON.stringify({exam_id: window.location.pathname.split('/')[2], question_id: questionId, selected: selected})
      });
    } catch (err) { console.error('autosave error', err); }
  }

  // autosave all answers
  async function autosaveAll(){
    const answers = {};
    document.querySelectorAll('.answer-input:checked').forEach(inp => answers[inp.name] = inp.value);
    try {
      await fetch('/exam-autosave-all/', {
        method:'POST',
        headers: {'X-CSRFToken': csrftoken, 'Content-Type': 'application/json'},
        body: JSON.stringify({exam_id: window.location.pathname.split('/')[2], answers: answers})
      });
    } catch (err) { console.error('autosaveAll error', err); }
  }

  // listen changes
  answerInputs.forEach(inp=>{
    inp.addEventListener('change', async e=>{
      const qid = e.target.name;
      const val = e.target.value;
      updateProgress();
      await autosaveAnswer(qid, val);
    });
  });

  // periodic autosave
  autosaveInterval = setInterval(autosaveAll, 8000);
  if (saveNowBtn) saveNowBtn.addEventListener('click', autosaveAll);

  // prevent cheat actions
  document.addEventListener('contextmenu', e => e.preventDefault());
  ['copy','cut','paste'].forEach(ev => document.addEventListener(ev, e => e.preventDefault()));

  // blur/tab detection
  window.addEventListener('blur', ()=> {
    warnings++;
    if (warningsEl) warningsEl.textContent = `Warnings: ${warnings}`;
    addAlert('Window lost focus');
    if (warnings >= 3) postProctorLog('multiple_tab_switch');
  });
  document.addEventListener('visibilitychange', ()=> {
    if (document.hidden) {
      warnings++;
      if (warningsEl) warningsEl.textContent = `Warnings: ${warnings}`;
      addAlert('Tab switched / hidden');
    }
  });

  function addAlert(text){
    if (!alertsList) return;
    const li = document.createElement('li');
    li.textContent = `${new Date().toLocaleTimeString()} — ${text}`;
    alertsList.prepend(li);
  }

  async function postProctorLog(alert){
    try {
      await fetch('/proctor-log/', {
        method:'POST',
        headers:{'X-CSRFToken': csrftoken, 'Content-Type':'application/json'},
        body: JSON.stringify({exam_id: window.location.pathname.split('/')[2], alert: alert})
      });
    } catch (err) { console.error('proctor-log err', err); }
  }

  // camera start and snapshot
  async function startCamera(){
    if (!video) return;
    try {
      cameraStream = await navigator.mediaDevices.getUserMedia({video:{width:640}, audio:false});
      video.srcObject = cameraStream;
      if (proctorStatus) proctorStatus.textContent = 'Camera ready';
    } catch (err){
      console.error('camera error', err);
      if (proctorStatus) { proctorStatus.textContent = 'Camera unavailable'; proctorStatus.classList.remove('text-success'); proctorStatus.classList.add('text-danger'); }
    }
  }
  startCamera();

  async function sendSnapshot(){
    if (!video || video.readyState < 2) return;
    const ctx = canvas.getContext('2d');
    ctx.drawImage(video, 0, 0, canvas.width, canvas.height);
    const dataUrl = canvas.toDataURL('image/jpeg', 0.7);
    try {
      const res = await fetch('/proctor-api/', {
        method:'POST',
        headers:{ 'X-CSRFToken': csrftoken, 'Content-Type':'application/x-www-form-urlencoded' },
        body: new URLSearchParams({image: dataUrl})
      });
      const json = await res.json();
      if (json.alert && json.alert !== 'ok'){
        addAlert(json.alert);
        if (proctorStatus) { proctorStatus.textContent = 'Alert'; proctorStatus.classList.remove('text-success'); proctorStatus.classList.add('text-warning'); }
      } else {
        if (proctorStatus) { proctorStatus.textContent = 'OK'; proctorStatus.classList.remove('text-warning','text-danger'); proctorStatus.classList.add('text-success'); }
      }
    } catch (err) {
      console.error('proctor post error', err);
      if (proctorStatus) { proctorStatus.textContent = 'Error'; proctorStatus.classList.remove('text-success'); proctorStatus.classList.add('text-danger'); }
    }
  }

  snapshotInterval = setInterval(sendSnapshot, 12000);
  if (testBtn) testBtn.addEventListener('click', sendSnapshot);

  if (toggleCameraBtn) {
    toggleCameraBtn.addEventListener('click', function(){
      if (cameraStream) {
        cameraStream.getTracks().forEach(t => t.stop());
        cameraStream = null;
        video.srcObject = null;
        toggleCameraBtn.textContent = 'Start Camera';
        proctorStatus.textContent = 'Camera stopped';
      } else {
        startCamera();
        toggleCameraBtn.textContent = 'Stop Camera';
      }
    });
  }

  // on submit, cleanup
  if (formEl) {
    formEl.addEventListener('submit', function(){
      clearInterval(autosaveInterval);
      clearInterval(snapshotInterval);
      if (cameraStream) cameraStream.getTracks().forEach(t => t.stop());
    });
  }

  // beforeunload quick save
  window.addEventListener('beforeunload', function(){
    navigator.sendBeacon && navigator.sendBeacon('/exam-autosave-all/', JSON.stringify({ exam_id: window.location.pathname.split('/')[2] }));
  });

})();
