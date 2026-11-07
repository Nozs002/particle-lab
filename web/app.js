const $ = (selector) => document.querySelector(selector);
const original = $('#original');
const mask = $('#mask');
let uploaded = false;
let toastTimer;
let sourceData = null;
let analysisResult = null;
let busy = false;
let imageRevision = 0;

function updateRunButton() {
  $('#analyze').textContent = busy ? 'Đang xử lý…' : $('#method').value === 'otsu' ? '▷ Chạy Otsu' : '▷ Xem cấu hình phân tích';
  $('#analyze').disabled = busy;
}

function clearResult() {
  analysisResult = null;
  $('#otsu-result').hidden = true;
  $('#mask-caption').textContent = 'Mặt nạ minh họa';
  $('#mask-size').textContent = 'Ảnh mẫu';
  $('.sample-tag').textContent = uploaded ? 'ẢNH GỐC' : 'DEMO';
  $('#view-status').textContent = uploaded ? 'Ảnh đã tải · chưa phân tích' : 'Dữ liệu tổng hợp minh họa';
}
const methods = {
  global: ['Global threshold', 'Ngưỡng cố định do bạn lựa chọn cho toàn ảnh.', 'Ngưỡng toàn cục · thủ công'],
  otsu: ['Otsu', 'Tự động chọn ngưỡng bằng cách cực đại hóa phương sai giữa hai lớp.', 'Ngưỡng toàn cục · tự động'],
  triangle: ['Triangle', 'Chọn ngưỡng theo khoảng cách trên histogram; phù hợp để khảo sát phân bố mức xám lệch.', 'Ngưỡng toàn cục · tự động'],
  sauvola: ['Local · Sauvola', 'Tính ngưỡng theo trung bình và độ lệch chuẩn trong từng cửa sổ lân cận.', 'Ngưỡng cục bộ · Sauvola'],
  molim: ['MoLiM', 'Giới hạn histogram theo mode rồi tính trung bình phần được giữ lại.', 'Ngưỡng toàn cục · limited mean'],
  dilim: ['DiLiM', 'Giới hạn histogram theo các nhánh mode, mean hoặc median rồi tính ngưỡng trung bình.', 'Ngưỡng toàn cục · limited mean'],
};

function updateConfiguration() {
  const method = $('#method').value;
  $('#method-description').textContent = methods[method][1];
  $('#method-family').textContent = methods[method][2];
  $('#global-settings').hidden = method !== 'global';
  $('#local-settings').hidden = method !== 'sauvola';
  $('#limited-settings').hidden = !['molim', 'dilim'].includes(method);
  $('#summary-method').textContent = methods[method][0];
  $('#summary-components').textContent = `Liên thông ${$('#connectivity').value}`;
  const selected = [...document.querySelectorAll('[name=measurement]:checked')].map(input => input.value);
  $('#summary-measures').textContent = `${selected.length} phép đo`;
  document.querySelectorAll('[data-measure]').forEach(cell => { cell.hidden = !selected.includes(cell.dataset.measure); });
  $('.empty').colSpan = selected.length + 2;
  updateRunButton();
}

function toast(message) {
  $('#toast').textContent = message;
  $('#toast').hidden = false;
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => { $('#toast').hidden = true; }, 5000);
}

function drawSample() {
  const ctx = original.getContext('2d');
  const binary = mask.getContext('2d');
  const labels = $('#labels');
  const labelContext = labels.getContext('2d');
  original.width = original.height = mask.width = mask.height = 512;
  labels.width = labels.height = 512;
  labelContext.fillStyle = '#10181c';
  labelContext.fillRect(0, 0, 512, 512);
  const background = ctx.createLinearGradient(0, 0, 512, 512);
  background.addColorStop(0, '#17212b');
  background.addColorStop(1, '#46505a');
  ctx.fillStyle = background;
  ctx.fillRect(0, 0, 512, 512);
  binary.fillStyle = '#10181c';
  binary.fillRect(0, 0, 512, 512);
  for (let i = 0; i < 16; i++) {
    const x = 66 + (i % 4) * 125 + Math.sin(i * 13) * 15;
    const y = 65 + Math.floor(i / 4) * 125 + Math.cos(i * 7) * 15;
    const rx = 23 + (i * 7 % 15);
    const ry = 22 + (i * 11 % 17);
    const rotation = i * 0.7;
    ctx.save();
    ctx.shadowColor = '#d4e4e5';
    ctx.shadowBlur = 8;
    const glow = ctx.createRadialGradient(x - 7, y - 8, 2, x, y, rx + 5);
    glow.addColorStop(0, '#e1e7e5');
    glow.addColorStop(0.65, '#a5b7b9');
    glow.addColorStop(1, '#64777e');
    ctx.fillStyle = glow;
    ctx.beginPath();
    ctx.ellipse(x, y, rx, ry, rotation, 0, Math.PI * 2);
    ctx.fill();
    ctx.restore();
    binary.fillStyle = '#d8f0e4';
    binary.beginPath();
    binary.ellipse(x, y, rx, ry, rotation, 0, Math.PI * 2);
    binary.fill();
    labelContext.fillStyle = `hsl(${i * 137.5 % 360} 55% 63%)`;
    labelContext.beginPath();
    labelContext.ellipse(x, y, rx, ry, rotation, 0, Math.PI * 2);
    labelContext.fill();
    labelContext.fillStyle = '#102820';
    labelContext.font = 'bold 18px sans-serif';
    labelContext.textAlign = 'center';
    labelContext.textBaseline = 'middle';
    labelContext.fillText(String(i + 1), x, y);
  }
  $('#dimensions').textContent = '512 × 512 px';
}

async function loadFile(file) {
  if (!file) return;
  if (!['image/png', 'image/jpeg', 'image/webp'].includes(file.type)) return toast('Vui lòng chọn ảnh PNG, JPG hoặc WEBP.');
  if (file.size > 10 * 1024 * 1024) return toast('Ảnh vượt quá giới hạn 10 MB.');
  const revision = ++imageRevision;
  const fileData = await new Promise((resolve, reject) => {
    const reader = new FileReader();
    reader.onload = () => resolve(reader.result);
    reader.onerror = () => reject(new Error('Không đọc được tệp ảnh.'));
    reader.readAsDataURL(file);
  }).catch(error => { toast(error.message); return null; });
  if (!fileData || revision !== imageRevision) return;
  const url = URL.createObjectURL(file);
  const image = new Image();
  image.onload = () => {
    if (revision !== imageRevision) { URL.revokeObjectURL(url); return; }
    clearResult();
    sourceData = fileData;
    const scale = Math.min(1, 1600 / Math.max(image.width, image.height));
    original.width = Math.max(1, Math.round(image.width * scale));
    original.height = Math.max(1, Math.round(image.height * scale));
    original.getContext('2d').drawImage(image, 0, 0, original.width, original.height);
    uploaded = true;
    $('.sample-tag').textContent = 'ẢNH GỐC';
    $('#file-info').textContent = `◈ ${file.name}`;
    $('#dimensions').textContent = `${image.width} × ${image.height} px`;
    $('#view-status').textContent = 'Ảnh đã tải · chưa phân tích';
    $('#mask-figure').hidden = true;
    $('#images').style.gridTemplateColumns = '1fr';
    $('.metric strong').innerHTML = '— <small>hạt</small>';
    $('.metric-note').textContent = 'Chờ kết nối bộ xử lý';
    setView('original');
    URL.revokeObjectURL(url);
    toast('Đã tải ảnh. Chọn Otsu để chạy phân đoạn ảnh.');
  };
  image.onerror = () => { URL.revokeObjectURL(url); toast('Không đọc được ảnh. Vui lòng chọn tệp khác.'); };
  image.src = url;
}

function setView(view) {
  document.querySelectorAll('[role=tab]').forEach(tab => tab.setAttribute('aria-selected', String(tab.dataset.view === view)));
  $('#original-figure').hidden = ['mask', 'labels'].includes(view);
  $('#mask-figure').hidden = (uploaded && !analysisResult) || !['mask', 'compare'].includes(view);
  $('#labels-figure').hidden = uploaded || view !== 'labels';
  $('#view-empty').hidden = !(uploaded && ((view === 'mask' && !analysisResult) || view === 'labels'));
  $('#images').style.gridTemplateColumns = view === 'compare' && (!uploaded || analysisResult) ? '' : '1fr';
}

$('#image-file').addEventListener('change', event => loadFile(event.target.files[0]));
$('#dropzone').addEventListener('dragover', event => { event.preventDefault(); $('#dropzone').classList.add('dragging'); });
$('#dropzone').addEventListener('dragleave', () => $('#dropzone').classList.remove('dragging'));
$('#dropzone').addEventListener('drop', event => { event.preventDefault(); $('#dropzone').classList.remove('dragging'); loadFile(event.dataTransfer.files[0]); });
$('#method').addEventListener('change', () => {
  clearResult(); updateConfiguration(); setView('original');
});
$('#foreground').addEventListener('change', () => { clearResult(); setView('original'); });
$('#connectivity').addEventListener('change', updateConfiguration);
document.querySelectorAll('[name=measurement]').forEach(input => input.addEventListener('change', updateConfiguration));
$('#threshold').addEventListener('input', event => { $('#threshold-value').textContent = event.target.value; });
$('#window').addEventListener('input', event => { $('#window-value').textContent = `${event.target.value} × ${event.target.value}`; });
document.querySelectorAll('[role=tab]').forEach(tab => tab.addEventListener('click', () => setView(tab.dataset.view)));
$('#analyze').addEventListener('click', async () => {
  if (busy) return;
  if ($('#method').value === 'otsu') {
    const revision = imageRevision;
    const foreground = $('#foreground').value;
    const method = $('#method').value;
    busy = true; updateRunButton();
    const controller = new AbortController();
    const timeout = setTimeout(() => controller.abort(), 60000);
    try {
      // Use the full uploaded file, not the scaled display canvas.
      const image = sourceData || original.toDataURL('image/png');
      const response = await fetch('/api/otsu', {
        method: 'POST', headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ image, foreground }), signal: controller.signal,
      });
      const result = await response.json().catch(() => { throw new Error('Không có API Otsu. Hãy chạy python server.py rồi mở web qua máy chủ này.'); });
      if (!response.ok) throw new Error(result.error || 'Không xử lý được ảnh.');
      if (revision !== imageRevision || method !== $('#method').value || foreground !== $('#foreground').value) return;
      const output = await new Promise((resolve, reject) => {
        const img = new Image(); img.onload = () => resolve(img); img.onerror = () => reject(new Error('Không đọc được mặt nạ kết quả.')); img.src = result.mask_png;
      });
      if (revision !== imageRevision || method !== $('#method').value || foreground !== $('#foreground').value) return;
      mask.width = output.width; mask.height = output.height;
      mask.getContext('2d').drawImage(output, 0, 0);
      analysisResult = result;
      $('#otsu-result').hidden = false;
      $('#result-threshold').textContent = result.threshold;
      $('#result-time').textContent = `${result.threshold_ms.toFixed(2)} ms`;
      $('#result-foreground').textContent = `${(result.foreground_fraction * 100).toFixed(2)}%`;
      $('#result-warning').textContent = result.warnings.join(' ');
      $('#mask-caption').textContent = 'Mặt nạ Otsu';
      $('#mask-size').textContent = `${result.width} × ${result.height} px`;
      $('#view-status').textContent = 'Otsu · kết quả thật · chưa hậu xử lý';
      $('.sample-tag').textContent = 'OTSU';
      $('.metric strong').innerHTML = '— <small>hạt</small>';
      $('.metric-note').textContent = 'Chưa gán nhãn và đếm đối tượng';
      setView('compare');
      toast('Đã chạy Otsu. Cấu hình lọc, liên thông và phép đo chưa được áp dụng ở bước này.');
    } catch (error) {
      toast(error.name === 'AbortError' ? 'Yêu cầu quá thời gian. Hãy thử ảnh nhỏ hơn.' : error.message || 'Không kết nối được máy chủ.');
    } finally {
      clearTimeout(timeout); busy = false; updateRunButton();
    }
    return;
  }
  const local = $('#method').value === 'sauvola';
  const fields = local ? ['#area', '#k-value', '#r-value'] : ['#area'];
  const invalid = fields.map(selector => $(selector)).find(input => !input.checkValidity());
  if (invalid) {
    invalid.reportValidity();
    return;
  }
  if (!document.querySelector('[name=measurement]:checked')) return toast('Chọn ít nhất một phép đo hình học.');
  setView(uploaded ? 'original' : 'compare');
  toast(`Cấu hình: ${methods[$('#method').value][0]} · liên thông ${$('#connectivity').value} · diện tích ≥ ${$('#area').value} px². Chưa chạy thuật toán; ảnh mẫu không thay đổi theo cấu hình.`);
});
$('#reset').addEventListener('click', () => {
  imageRevision++; sourceData = null; clearResult();
  uploaded = false;
  $('#image-file').value = '';
  $('#method').value = 'otsu';
  $('#method').dispatchEvent(new Event('change'));
  $('#area').value = '20'; $('#window').value = '31'; $('#k-value').value = '0.2';
  $('#r-value').value = '128'; $('#threshold').value = '128'; $('#threshold-value').textContent = '128';
  $('#foreground').value = 'bright'; $('#connectivity').value = '8';
  $('#exclude-edges').checked = $('#force-partition').checked = false;
  document.querySelectorAll('[name=measurement]').forEach(input => { input.checked = true; });
  updateConfiguration();
  $('#window-value').textContent = '31 × 31';
  $('#file-info').textContent = '◈ particles_sample · ảnh minh họa';
  $('#view-status').textContent = 'Dữ liệu tổng hợp minh họa';
  $('#mask-caption').textContent = 'Mặt nạ minh họa'; $('#mask-size').textContent = 'Ảnh mẫu';
  $('.sample-tag').textContent = 'DEMO';
  $('.metric strong').innerHTML = '16 <small>hạt</small>';
  $('.metric-note').textContent = 'Dữ liệu mẫu tổng hợp';
  drawSample(); setView('compare');
});
drawSample();
updateConfiguration();
