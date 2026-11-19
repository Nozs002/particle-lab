const $ = (selector) => document.querySelector(selector);
const original = $('#original');
const mask = $('#mask');
let uploaded = false;
let toastTimer;
let sourceData = null;
let analysisResult = null;
let busy = false;
let loadingImage = false;
let previewRevision = 0;
let currentPage = 0;
let currentFilename = "";
let imageRevision = 0;
const emptyTable = $('tbody').innerHTML;

function updateRunButton() {
  $('#analyze').textContent = busy || loadingImage ? 'Đang xử lý…' : `▷ Chạy ${methods[$('#method').value][0]}`;
  $('#analyze').disabled = busy || loadingImage;
}

function clearResult() {
  analysisResult = null;
  $('#otsu-result').hidden = true;
  $('tbody').innerHTML = emptyTable;
  document.querySelectorAll('.metric strong').forEach(item => { item.textContent = '—'; });
  $('.metric>span').textContent = 'Đối tượng sau lọc';
  $('.metric-note').textContent = 'Chờ chạy phân tích';
  if (!uploaded) drawSample();
  $('#mask-caption').textContent = 'Mặt nạ minh họa';
  $('#mask-size').textContent = 'Ảnh mẫu';
  $('#labels-caption').textContent = 'Nhãn đối tượng minh họa'; $('#labels-size').textContent = '16 vùng mẫu';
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
  if ($('.empty')) $('.empty').colSpan = selected.length + 2;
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
  const isTiff = /\.tiff?$/i.test(file.name) || ['image/tiff', 'image/x-tiff'].includes(file.type);
  if (!isTiff && !['image/png', 'image/jpeg', 'image/webp'].includes(file.type)) return toast('Vui lòng chọn ảnh PNG, JPG, WEBP, TIF hoặc TIFF.');
  if (file.size > 10 * 1024 * 1024) return toast('Ảnh vượt quá giới hạn 10 MB.');
  previewRevision++; loadingImage = false; updateRunButton();
  const revision = ++imageRevision;
  const fileData = await new Promise((resolve, reject) => {
    const reader = new FileReader();
    reader.onload = () => resolve(reader.result);
    reader.onerror = () => reject(new Error('Không đọc được tệp ảnh.'));
    reader.readAsDataURL(file);
  }).catch(error => { toast(error.message); return null; });
  if (!fileData || revision !== imageRevision) return;
  if (isTiff) {
    const tiffData = 'data:image/tiff;base64,' + fileData.split(',')[1];
    await loadTiffPreview(tiffData, file.name, 0); return;
  }
  const url = URL.createObjectURL(file);
  const image = new Image();
  image.onload = () => {
    if (revision !== imageRevision) { URL.revokeObjectURL(url); return; }
    clearResult();
    sourceData = fileData; currentPage = 0; currentFilename = file.name;
    $('#tiff-settings').hidden = true; $('#image-info').textContent = '';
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
    $('.metric-note').textContent = 'Chờ chạy phân tích';
    setView('original');
    URL.revokeObjectURL(url);
    toast('Đã tải ảnh. Chọn phương pháp và chạy phân tích.');
  };
  image.onerror = () => { URL.revokeObjectURL(url); toast('Không đọc được ảnh. Vui lòng chọn tệp khác.'); };
  image.src = url;
}

async function loadTiffPreview(data, filename, page) {
  const token = ++previewRevision;
  imageRevision++; loadingImage = true; updateRunButton();
  const controller = new AbortController();
  const timeout = setTimeout(() => controller.abort(), 60000);
  try {
    const response = await fetch('/api/preview', {
      method: 'POST', headers: {'Content-Type': 'application/json'},
      body: JSON.stringify({image: data, page}), signal: controller.signal,
    });
    const result = await response.json().catch(() => { throw new Error('Cần chạy lại python server.py để xem ảnh TIFF.'); });
    if (!response.ok) throw new Error(result.error || 'Không đọc được TIFF.');
    const buffer = document.createElement('canvas');
    await loadResultImage(result.preview_png, buffer);
    if (token !== previewRevision) return;
    clearResult();
    sourceData = data; currentPage = page; currentFilename = filename; uploaded = true;
    const scale = Math.min(1, 1600/Math.max(result.width, result.height));
    original.width = Math.max(1, Math.round(result.width*scale));
    original.height = Math.max(1, Math.round(result.height*scale));
    original.getContext('2d').drawImage(buffer, 0, 0, original.width, original.height);
    $('#file-info').textContent = `◈ ${filename}`;
    $('#dimensions').textContent = `${result.width} × ${result.height} px`;
    $('#tiff-settings').hidden = result.image_info.page_count <= 1;
    $('#tiff-page').max = result.image_info.page_count;
    $('#tiff-page').value = page + 1;
    $('#page-count').textContent = `/ ${result.image_info.page_count}`;
    $('#image-info').textContent = [`TIFF ${result.image_info.source_bits} bit · trang ${page+1}/${result.image_info.page_count}`, ...result.warnings].join(' · ');
    $('.sample-tag').textContent = 'TIFF';
    $('#view-status').textContent = 'Ảnh xám đầu vào · chưa phân tích';
    setView('original');
    toast('Đã tải TIFF. Xem trước và thuật toán dùng cùng ảnh xám 8 bit.');
  } catch (error) {
    if (token === previewRevision) {
      $('#tiff-page').value = currentPage+1;
      toast(error.name === 'AbortError' ? 'Đọc TIFF quá thời gian. Hãy thử tệp nhỏ hơn.' : error.message);
    }
  } finally {
    clearTimeout(timeout);
    if (token === previewRevision) { loadingImage = false; updateRunButton(); }
  }
}

$('#tiff-page').addEventListener('change', () => {
  if (!$('#tiff-page').checkValidity()) { $('#tiff-page').reportValidity(); return; }
  if (sourceData && Number($('#tiff-page').value)-1 !== currentPage) {
    loadTiffPreview(sourceData, currentFilename, Number($('#tiff-page').value)-1);
  }
});

function setView(view) {
  document.querySelectorAll('[role=tab]').forEach(tab => tab.setAttribute('aria-selected', String(tab.dataset.view === view)));
  $('#original-figure').hidden = ['mask', 'labels'].includes(view);
  $('#mask-figure').hidden = (uploaded && !analysisResult) || !['mask', 'compare'].includes(view);
  $('#labels-figure').hidden = view !== 'labels' || (!analysisResult?.labels_png && uploaded);
  $('#view-empty').hidden = !(uploaded && ((view === 'mask' && !analysisResult) || (view === 'labels' && !analysisResult?.labels_png)));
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
function loadResultImage(url, canvas) {
  return new Promise((resolve, reject) => {
    const image = new Image();
    image.onload = () => {
      canvas.width = image.width; canvas.height = image.height;
      canvas.getContext('2d').drawImage(image, 0, 0); resolve();
    };
    image.onerror = () => reject(new Error('Không đọc được ảnh kết quả.'));
    image.src = url;
  });
}

function showParticles(result) {
  const rows = result.particles || [];
  const body = $('tbody');
  body.replaceChildren();
  if (!rows.length) {
    body.innerHTML = emptyTable;
    $('.empty strong').textContent = 'Không có đối tượng sau lọc';
    $('.empty span').textContent = 'Kiểm tra chiều đối tượng, phương pháp hoặc diện tích tối thiểu.';
  }
  for (const row of rows) {
    const tr = document.createElement('tr');
    const fields = [
      [null, row.label], ['area', row.area_px], ['perimeter', row.perimeter_grid_px],
      ['circularity', row.circularity_grid?.toFixed(4)], ['feret', row.feret_px?.toFixed(3)],
      [null, `(${row.centroid_x.toFixed(2)}, ${row.centroid_y.toFixed(2)})`],
    ];
    for (const [measure, value] of fields) {
      const td = document.createElement('td');
      if (measure) td.dataset.measure = measure;
      td.textContent = value ?? '—'; tr.append(td);
    }
    body.append(tr);
  }
  const cards = document.querySelectorAll('.metric strong');
  cards[0].textContent = result.object_count;
  const mean = key => {
    const values = rows.map(row => row[key]).filter(value => typeof value === 'number');
    return values.length ? (values.reduce((a,b) => a+b, 0)/values.length).toFixed(3) : '—';
  };
  cards[1].textContent = mean('area_px'); cards[2].textContent = mean('circularity_grid');
  $('.metric>span').textContent = 'Đối tượng sau lọc';
  $('.metric-note').textContent = `Trước lọc: ${result.raw_object_count} vùng liên thông`;
  $('#labels-caption').textContent = 'Số trên hạt khớp cột ĐỐI TƯỢNG';
  $('#labels-size').textContent = `${result.object_count} đối tượng`;
  updateConfiguration();
}

function drawParticleNumbers(canvas, particles) {
  const ctx = canvas.getContext('2d');
  // Keep numbers readable when the full-resolution image is fitted in the viewer.
  const fontSize = Math.max(14, Math.max(canvas.width, canvas.height) / 360 * 14);
  ctx.save();
  ctx.font = `bold ${fontSize}px sans-serif`;
  ctx.textAlign = 'center';
  ctx.textBaseline = 'middle';
  ctx.lineJoin = 'round';
  ctx.lineWidth = fontSize / 4;
  ctx.strokeStyle = '#10181c';
  ctx.fillStyle = '#ffffff';
  for (const particle of particles) {
    const text = String(particle.label);
    const marginX = Math.min(canvas.width / 2, ctx.measureText(text).width / 2 + ctx.lineWidth);
    const marginY = Math.min(canvas.height / 2, fontSize / 2 + ctx.lineWidth);
    const x = Math.max(marginX, Math.min(canvas.width - marginX, particle.centroid_x));
    const y = Math.max(marginY, Math.min(canvas.height - marginY, particle.centroid_y));
    ctx.strokeText(text, x, y);
    ctx.fillText(text, x, y);
  }
  ctx.restore();
}

// Any changed processing parameter invalidates the previously displayed result.
document.querySelectorAll('.controls input:not([type=file]), .controls select').forEach(input => {
  input.addEventListener('input', () => {
    imageRevision++; clearResult(); updateConfiguration(); setView('original');
  });
});

$('#analyze').addEventListener('click', async () => {
  if (busy || loadingImage) return;
  const method = $('#method').value;
  const fields = ['#area', ...(method === 'sauvola' ? ['#k-value', '#r-value'] : [])];
  const invalid = fields.map(selector => $(selector)).find(input => !input.checkValidity());
  if (invalid) { invalid.reportValidity(); return; }
  const measurements = [...document.querySelectorAll('[name=measurement]:checked')].map(input => input.value);
  if (!measurements.length) return toast('Chọn ít nhất một phép đo hình học.');
  const revision = imageRevision;
  const foreground = $('#foreground').value;
  const parameters = method === 'global' ? {threshold: Number($('#threshold').value)}
    : method === 'sauvola' ? {window: Number($('#window').value), k: Number($('#k-value').value), r: Number($('#r-value').value)}
    : ['molim', 'dilim'].includes(method) ? {force: $('#force-partition').checked} : {};
  busy = true; updateRunButton();
  const controller = new AbortController();
  const timeout = setTimeout(() => controller.abort(), 60000);
  try {
    const image = sourceData || original.toDataURL('image/png');
    const response = await fetch('/api/analyze', {
      method: 'POST', headers: {'Content-Type': 'application/json'},
      body: JSON.stringify({image, page: currentPage, method, foreground, parameters, analyze_particles: true,
        connectivity: Number($('#connectivity').value), min_area: Number($('#area').value),
        exclude_edges: $('#exclude-edges').checked, measurements}), signal: controller.signal,
    });
    const result = await response.json().catch(() => { throw new Error('Không có API phân tích. Khởi động lại python server.py rồi tải lại trang.'); });
    if (!response.ok) throw new Error(result.error || 'Không xử lý được ảnh.');
    if (revision !== imageRevision) return;
    // Decode offscreen, then commit only if the configuration is still current.
    const maskBuffer = document.createElement('canvas');
    const labelBuffer = document.createElement('canvas');
    await Promise.all([loadResultImage(result.mask_png, maskBuffer), loadResultImage(result.labels_png, labelBuffer)]);
    if (revision !== imageRevision) return;
    drawParticleNumbers(labelBuffer, result.particles || []);
    for (const [target, buffer] of [[mask, maskBuffer], [$('#labels'), labelBuffer]]) {
      target.width = buffer.width; target.height = buffer.height;
      target.getContext('2d').drawImage(buffer, 0, 0);
    }
    analysisResult = result;
    $('#otsu-result').hidden = false;
    $('#result-threshold').textContent = result.threshold ?? `${result.threshold_summary.min.toFixed(1)}–${result.threshold_summary.max.toFixed(1)}`;
    $('#result-time').textContent = `${result.threshold_ms.toFixed(2)} ms`;
    $('#result-foreground').textContent = `${(result.foreground_fraction*100).toFixed(2)}%`;
    $('#result-warning').textContent = result.warnings.join(' ');
    $('#mask-caption').textContent = `Mặt nạ thô · ${methods[method][0]}`;
    $('#mask-size').textContent = `${result.width} × ${result.height} px`;
    $('#view-status').textContent = `${methods[method][0]} · nhãn và phép đo sau lọc`;
    $('.sample-tag').textContent = 'KẾT QUẢ';
    showParticles(result); setView('labels');
    toast(`Đã phân tích: ${result.object_count} đối tượng sau lọc. Số trên hạt khớp cột ĐỐI TƯỢNG trong bảng.`);
  } catch (error) {
    if (revision === imageRevision) toast(error.name === 'AbortError' ? 'Yêu cầu quá thời gian. Hãy thử ảnh nhỏ hơn.' : error.message || 'Không kết nối được máy chủ.');
  } finally {
    clearTimeout(timeout); busy = false; updateRunButton();
  }
});
$('#reset').addEventListener('click', () => {
  imageRevision++; previewRevision++; loadingImage = false; currentPage = 0; sourceData = null; clearResult();
  $('#tiff-settings').hidden = true; $('#image-info').textContent = ''; $('#tiff-page').value = '1';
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
  $('#labels-caption').textContent = 'Nhãn đối tượng minh họa'; $('#labels-size').textContent = '16 vùng mẫu';
  $('.sample-tag').textContent = 'DEMO';
  $('.metric strong').innerHTML = '16 <small>hạt</small>';
  $('.metric>span').textContent = 'Đối tượng minh họa';
  $('.metric-note').textContent = 'Dữ liệu mẫu tổng hợp';
  drawSample(); setView('compare');
});
drawSample();
updateConfiguration();
