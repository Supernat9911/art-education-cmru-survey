// เดโม: ส่งแบบสอบถามที่ผ่านการตรวจแล้วไปหน้าขอบคุณโดยไม่บันทึกข้อมูล
document.querySelectorAll('form[data-demo-next]').forEach(function (f) {
  f.addEventListener('submit', function (ev) {
    if (ev.defaultPrevented) return;
    ev.preventDefault();
    location.href = f.dataset.demoNext;
  });
});
