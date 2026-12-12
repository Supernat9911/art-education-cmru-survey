const form = document.querySelector('main form');
function updateProgress() {
  const count = form.querySelectorAll('input[type=radio]:checked').length;
  form.querySelector('progress').value = count;
  form.querySelector('.tracker span').textContent = count === 12
    ? 'ให้คะแนนครบแล้ว • ตรวจสอบคำตอบก่อนส่ง'
    : 'ให้คะแนนแล้ว ' + count + ' จาก 12 รายการ';
}
form.addEventListener('change', updateProgress);
window.addEventListener('pageshow', updateProgress);
