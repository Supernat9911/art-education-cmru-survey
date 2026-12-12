    ev.preventDefault();
    try {
      const fields=Object.fromEntries(new FormData(form));
      delete fields.unused;
      const id=form.dataset.id ||= 'id-'+crypto.randomUUID();
      const res=await fetch('/api/save',{method:'POST',headers:{'Content-Type':'application/json'},
        body:JSON.stringify({...fields,id,group:Number(form.dataset.group),notice:form.querySelector('.notice').textContent.trim()})});
      if(!res.ok || !(await res.json()).ok)throw Error(res.status);
      try{sessionStorage.removeItem(key)}catch{}
      document.querySelector('main').innerHTML='<section class="card center"><h1>บันทึกคำตอบแล้ว</h1><p>ขอบคุณที่ร่วมพัฒนาหลักสูตรศิลปศึกษา</p><a href="/">กลับหน้าหลัก</a></section>';
      window.scrollTo(0,0);
    } catch(err) {
      btn.disabled=false;
      btn.textContent='ส่งอีกครั้ง';
      status.textContent=err.message==='400'?'ตรวจคะแนนและลบข้อมูลส่วนตัวออกก่อนส่ง':'ยังยืนยันการบันทึกไม่ได้ กรุณาลองอีกครั้ง';
      status.scrollIntoView({block:'center'});
    }
