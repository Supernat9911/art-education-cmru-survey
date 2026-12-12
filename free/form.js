(function () {
  'use strict';
  const form = document.querySelector('form.survey');
  if (!form) return;
  const status = form.querySelector('.tracker span');
  const bar = form.querySelector('.tracker progress');
  const questions = Array.from(form.querySelectorAll('.question'));
  const total = questions.length * 2;
  const text = form.querySelector('textarea[name=feedback]');
  const count = form.querySelector('.hint .count');
  const warn = form.querySelector('.pii-warn');
  const key = form.dataset.draft;
  const PII = /[@\x00-\x09\x0b-\x1f]|(?:[0-9๐-๙][ .()-]*){9}/u;
  const requestKey = key + '-request';
  let pending = null;
  try { pending = JSON.parse(sessionStorage.getItem(requestKey) || 'null'); } catch {}

  function answered(q) {
    return q.querySelectorAll('input[type=radio]:checked').length;
  }

  function update() {
    let done = 0;
    questions.forEach(function (q) {
      const n = answered(q);
      done += n;
      q.classList.toggle('complete', n === 2);
      if (n === 2) q.classList.remove('missing');
    });
    bar.value = done;
    form.querySelectorAll('.rate').forEach(function (field) {
      const selected = field.querySelector('input:checked');
      const message = field.querySelector('.answer-status');
      field.classList.toggle('has-answer', !!selected);
      const next = selected ? '✓ เลือกแล้ว: ' + selected.value + ' คะแนน · เปลี่ยนได้' : 'ยังไม่ได้เลือกคะแนน';
      if (message && message.textContent !== next) message.textContent = next;
    });
    status.textContent = done === total
      ? 'ให้คะแนนครบแล้ว • ตรวจสอบคำตอบก่อนส่ง'
      : 'ให้คะแนนแล้ว ' + done + ' จาก ' + total + ' รายการ';
    if (text) {
      count.textContent = text.value.length.toLocaleString('th-TH');
      warn.hidden = !PII.test(text.value);
    }
  }

  function save() {
    if (!key) return;
    try {
      const data = {};
      new FormData(form).forEach(function (v, k) { if (k !== 'csrf' && k !== 'consent') data[k] = v; });
      sessionStorage.setItem(key, JSON.stringify(data));
    } catch (e) { /* storage ไม่พร้อม: ข้ามได้ */ }
  }

  function restore() {
    if (!key || form.querySelector('input[type=radio]:checked')) return;
    try {
      const data = JSON.parse(sessionStorage.getItem(key) || '{}');
      Object.keys(data).forEach(function (k) {
        if (k === 'feedback' && text && !text.value) text.value = data[k];
        const el = form.querySelector('input[type=radio][name="' + CSS.escape(k) + '"][value="' + CSS.escape(data[k]) + '"]');
        if (el) el.checked = true;
      });
    } catch (e) { /* ignore */ }
  }

  form.addEventListener('change', function () { update(); save(); });
  if (text) text.addEventListener('input', function () { update(); save(); });

  form.addEventListener('submit', async function (ev) {
    const missing = questions.filter(function (q) { return answered(q) < 2; });
    questions.forEach(function (q) { q.classList.toggle('missing', answered(q) < 2); });
    const consent = form.querySelector('input[name=consent]');
    if (missing.length) {
      ev.preventDefault();
      status.textContent = 'ยังไม่ได้ให้คะแนน ' + missing.length + ' ข้อ (ไฮไลต์สีแดง)';
      missing[0].scrollIntoView({ behavior: 'smooth', block: 'start' });
      const first = missing[0].querySelector('input[type=radio]:not(:checked)');
      if (first) first.focus({ preventScroll: true });
      return;
    }
    if (text && PII.test(text.value)) {
      ev.preventDefault();
      text.focus();
      return;
    }
    if (!consent.checked) {
      ev.preventDefault();
      consent.focus();
      consent.closest('.card').scrollIntoView({ behavior: 'smooth', block: 'center' });
      status.textContent = 'โปรดยืนยันการยินยอมให้ใช้ข้อมูลก่อนส่ง';
      return;
    }
    const btn = form.querySelector('button');
    btn.disabled = true;
    btn.textContent = 'กำลังส่งคำตอบ…';
    ev.preventDefault();
    try {
      const fields=Object.fromEntries(new FormData(form));
      delete fields.unused;
      const payload=JSON.stringify({...fields,group:Number(form.dataset.group),notice:form.querySelector('.notice').textContent.trim()});
      if(!pending || pending.payload!==payload) pending={id:'id-'+crypto.randomUUID(),payload};
      try { sessionStorage.setItem(requestKey,JSON.stringify(pending)); } catch {}
      const id=pending.id;
      const res=await fetch('/api/save',{method:'POST',headers:{'Content-Type':'application/json'},
        body:JSON.stringify({...fields,id,group:Number(form.dataset.group),notice:form.querySelector('.notice').textContent.trim()})});
      if(!res.ok || !(await res.json()).ok)throw Error(res.status);
      try{sessionStorage.removeItem(key);sessionStorage.removeItem(requestKey)}catch{}
      pending=null;
      document.querySelector('main').innerHTML='<section class="card center"><h1>บันทึกคำตอบแล้ว</h1><p>ขอบคุณที่ร่วมพัฒนาหลักสูตรศิลปศึกษา</p><a href="/">กลับหน้าหลัก</a></section>';
      window.scrollTo(0,0);
    } catch(err) {
      btn.disabled=false;
      btn.textContent='ส่งอีกครั้ง';
      status.textContent=err.message==='400'?'ตรวจคะแนนและลบข้อมูลส่วนตัวออกก่อนส่ง':err.message==='409'?'ประกาศการใช้ข้อมูลมีการเปลี่ยนแปลง กรุณาโหลดหน้าใหม่และอ่านประกาศอีกครั้ง':err.message==='503'?'ขณะนี้ระบบยังไม่เปิดรับคำตอบ กรุณากลับมาใหม่ภายหลัง':'ยังยืนยันการบันทึกไม่ได้ กรุณาลองอีกครั้ง';
      status.scrollIntoView({block:'center'});
    }

  });

  // กลับมาหน้าเดิมด้วยปุ่มย้อนกลับ: เปิดปุ่มส่งอีกครั้งและนับความคืบหน้าใหม่
  window.addEventListener('pageshow', function () {
    const btn = form.querySelector('button');
    if (btn && btn.textContent.indexOf('กำลังส่ง') === 0) { btn.disabled = false; btn.textContent = 'ส่งคำตอบ →'; }
    update();
  });
  restore();
  update();
})();
