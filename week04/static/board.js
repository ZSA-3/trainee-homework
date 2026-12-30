const $ = selector => document.querySelector(selector);
const palette = {
  lemon: ['柠檬黄', 'flower'], lilac: ['丁香紫', 'planet'], sky: ['天空蓝', 'cloud'],
  peach: ['蜜桃橙', 'star'], mint: ['薄荷绿', 'heart']
};
const colors = Object.keys(palette);
const search = $('#search');
const add = $('#add');
const edit = $('#edit');
const dialog = $('dialog');
const reduceMotion = matchMedia('(prefers-reduced-motion: reduce)');
let todos = [];
let loaded = false;
let editing = null;
let deleting = false;
let toastTimer;

function showNotice(message) {
  $('#notice').textContent = message;
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => { $('#notice').textContent = ''; }, 2200);
}

function dateLabel() {
  const today = new Date();
  const date = today.toLocaleDateString('zh-CN', {dateStyle: 'long'});
  $('time').textContent = date + '　' + today.toLocaleDateString('zh-CN', {weekday: 'long'});
}
dateLabel();
window.addEventListener('focus', dateLabel);
if (!navigator.platform.includes('Mac')) $('kbd').textContent = 'Ctrl K';
document.addEventListener('keydown', event => {
  if (dialog.open) return;
  if ((event.metaKey || event.ctrlKey) && event.key.toLowerCase() === 'k') {
    event.preventDefault();
    search.focus();
    search.select();
  }
});

function setTheme(mode) {
  const dark = mode === 'dark';
  document.documentElement.classList.toggle('dark', dark);
  $('#theme use').setAttribute('href', dark ? '#sun' : '#moon');
  $('#theme').title = dark ? '切换浅色模式' : '切换深色模式';
  $('#theme').setAttribute('aria-label', $('#theme').title);
}
setTheme(localStorage.getItem('theme'));
$('#theme').onclick = () => {
  const mode = document.documentElement.classList.contains('dark') ? 'light' : 'dark';
  localStorage.setItem('theme', mode);
  setTheme(mode);
};

for (const group of document.querySelectorAll('.palette')) {
  for (const color of colors) {
    const label = document.createElement('label');
    label.dataset.color = color;
    label.title = palette[color][0];
    label.innerHTML = '<input name="color" type="radio"><svg><use href="#check"/></svg>';
    const radio = label.querySelector('input');
    radio.value = color;
    radio.setAttribute('aria-label', label.title);
    group.append(label);
  }
}
add.elements.color.value = colors[0];

async function request(path = '', method = 'GET', data) {
  const response = await fetch('/api/todos' + path, {
    method, headers: {'Content-Type': 'application/json'}, body: JSON.stringify(data)
  });
  const result = await response.json();
  if (!response.ok) throw new Error(result.error || '操作失败，请重试');
  return result;
}

function errorText(error) {
  return error instanceof TypeError || error instanceof SyntaxError
    ? '无法连接待办服务，请检查服务是否运行。' : error.message;
}

// 移动前后都记下卡片的位置，已有卡片从原处滑入，新卡片从小到大弹出。
function rearrange(change, movingId) {
  const before = new Map();
  const nodes = () => document.querySelectorAll('.card, .heading, .empty:not([hidden])');
  if (!reduceMotion.matches) {
    for (const node of nodes()) before.set(node, node.getBoundingClientRect());
  }
  change();
  if (reduceMotion.matches) return;
  for (const node of nodes()) {
    const after = node.getBoundingClientRect();
    if (!after.width) continue;
    const prev = before.get(node);
    const moving = node.id === 'todo-' + movingId;
    node.getAnimations().forEach(animation => animation.cancel());
    if (prev?.width) {
      const dx = prev.left - after.left, dy = prev.top - after.top;
      const sx = prev.width / after.width, sy = prev.height / after.height;
      if (!dx && !dy && sx === 1 && sy === 1) continue;
      const from = 'translate(' + dx + 'px,' + dy + 'px) scale(' + sx + ',' + sy + ')';
      node.animate([
        {transform: from, transformOrigin: '0 0', zIndex: moving ? 4 : 1},
        {transform: 'none', transformOrigin: '0 0', zIndex: moving ? 4 : 1}
      ], {duration: moving ? 520 : 390, easing: 'cubic-bezier(.22,.78,.2,1)'});
    } else {
      node.animate([
        {opacity:0, transform:'translateY(14px) scale(.91)'},
        {opacity:1, transform:'translateY(0) scale(1)'}
      ], {duration:360, easing:'cubic-bezier(.2,.95,.35,1.25)'});
    }
  }
}

function makeCard(id) {
  const card = $('#item').content.firstElementChild.cloneNode(true);
  card.id = 'todo-' + id;
  card.querySelector('.more').onclick = () => openEdit(id);
  card.querySelector('input').onchange = event => toggle(id, event.target);
  return card;
}

function updateCard(card, todo) {
  card.dataset.color = todo.color;
  card.classList.toggle('complete', todo.completed);
  card.querySelector('h3').textContent = todo.title;
  card.querySelector('.more').setAttribute('aria-label', '编辑待办 ' + todo.title);
  const checkbox = card.querySelector('input');
  checkbox.checked = todo.completed;
  checkbox.setAttribute('aria-label', (todo.completed ? '取消完成 ' : '标记完成 ') + todo.title);
  card.querySelector('.toggle span').textContent = todo.completed ? '已完成' : '标记完成';
  const sticker = card.querySelector('.sticker use');
  const href = '/art.svg#' + palette[todo.color][1];
  if (sticker.getAttribute('href') !== href) sticker.setAttribute('href', href);
}

// 在已加载的清单上即时搜索，两组同时过滤，输入框清空后恢复全部。
function render(movingId) {
  if (!loaded) return;
  const query = search.value.trim().toLowerCase();
  const matches = todos.filter(todo => todo.title.toLowerCase().includes(query));
  const focus = document.activeElement;
  rearrange(() => {
    const keep = new Set();
    const counts = {pending: 0, done: 0};
    for (const todo of matches) {
      const group = todo.completed ? 'done' : 'pending';
      const container = $('#' + group);
      const card = $('#todo-' + todo.id) || makeCard(todo.id);
      updateCard(card, todo);
      keep.add(card);
      const next = container.children[counts[group]++];
      if (next !== card) container.insertBefore(card, next || null);
    }
    for (const old of document.querySelectorAll('.card')) {
      if (!keep.has(old)) old.remove();
    }
    for (const group of ['pending', 'done']) {
      $('#' + group + '-count').textContent = counts[group];
      $('#empty-' + group).hidden = counts[group] > 0;
    }
    $('#empty-pending span').textContent = query ? '没有匹配的待办事项' :
      todos.length ? '全部完成，休息一下吧！' : '写下第一件待办，开始今天的清单';
    $('#empty-done span').textContent = query ? '没有匹配的已完成事项' : '勾选完成的事项会出现在这里';
    if (movingId) setExpanded(true);
  }, movingId);
  if (focus?.isConnected && focus.matches('.toggle input')) focus.focus({preventScroll:true});
}

async function load() {
  $('#error').hidden = true;
  try {
    todos = await request();
    loaded = true;
    add.elements.color.value = colors[todos.length % colors.length];
    render();
  } catch (e) {
    $('#error span').textContent = errorText(e);
    $('#error').hidden = false;
  }
}
$('#error button').onclick = load;
search.oninput = () => {
  if (search.value.trim()) setExpanded(true);
  render();
};
function setExpanded(visible) {
  $('#finished').hidden = !visible;
  $('#collapse').setAttribute('aria-expanded', String(visible));
}
$('#collapse').onclick = () => rearrange(() => setExpanded($('#finished').hidden));

function view(mode) {
  $('main').classList.toggle('list', mode === 'list');
  for (const button of document.querySelectorAll('[data-view]')) {
    button.setAttribute('aria-pressed', String(button.dataset.view === mode));
  }
}
view(localStorage.getItem('view') || 'grid');
for (const button of document.querySelectorAll('[data-view]')) {
  button.onclick = () => {
    rearrange(() => view(button.dataset.view));
    localStorage.setItem('view', button.dataset.view);
  };
}

add.onsubmit = async event => {
  event.preventDefault();
  const input = $('#title'), submit = $('#add button');
  const title = input.value.trim(), color = add.elements.color.value;
  if (!title) {
    showNotice('请输入待办内容');
    return input.focus();
  }
  if (submit.disabled) return;
  submit.disabled = true;
  input.readOnly = true;
  try {
    if (!loaded) await load();
    if (!loaded) return;
    const todo = await request('', 'POST', {title, color});
    todos.push(todo);
    input.value = search.value = '';
    add.elements.color.value = colors[(colors.indexOf(color)+1) % colors.length];
    render();
    $('#todo-' + todo.id).scrollIntoView({block:'nearest', behavior:reduceMotion.matches?'instant':'smooth'});
    showNotice('已添加待办');
  } catch (e) {
    showNotice(errorText(e));
  } finally {
    submit.disabled = false;
    input.readOnly = false;
  }
};

async function toggle(id, box) {
  const completed = box.checked;
  if (box.hasAttribute('aria-busy')) {
    box.checked = !completed;
    return;
  }
  box.setAttribute('aria-busy', 'true');
  try {
    const saved = await request('/' + id, 'PATCH', {completed});
    todos = todos.map(t => t.id === id ? saved : t);
    render(id);
    const card = $('#todo-' + id);
    if (completed && card && !reduceMotion.matches) {
      card.classList.add('celebrate');
      setTimeout(() => card.classList.remove('celebrate'), 550);
    }
    showNotice(completed ? '已完成一件待办 ✓' : '已移回待办事项');
  } catch (e) {
    box.checked = !completed;
    showNotice(errorText(e));
  } finally {
    box.removeAttribute('aria-busy');
  }
}

function openEdit(id) {
  editing = todos.find(t => t.id === id);
  deleting = false;
  $('#edit-title').value = editing.title;
  edit.elements.color.value = editing.color;
  $('#edit-error').textContent = '';
  $('#dialog-title').textContent = '编辑待办';
  $('#save').textContent = '保存';
  $('#save').classList.remove('danger');
  $('#delete-message').hidden = true;
  $('#edit-fields').hidden = $('#edit-fields input').disabled = $('#delete').hidden = false;
  dialog.showModal();
  $('#edit-title').focus();
}
for (const button of edit.querySelectorAll('.cancel')) button.onclick = () => dialog.close();
$('#delete').onclick = () => {
  deleting = true;
  $('#edit-fields').hidden = $('#edit-title').disabled = $('#delete').hidden = true;
  $('#dialog-title').textContent = '删除待办？';
  $('#delete-message').hidden = false;
  $('#delete-message').textContent = '“' + editing.title + '” 将被永久删除。';
  $('#edit-error').textContent = '';
  $('#save').textContent = '确认删除';
  $('#save').classList.add('danger');
  $('.actions .cancel').focus();
};
edit.onsubmit = async event => {
  event.preventDefault();
  const title = $('#edit-title').value.trim();
  if (!deleting && !title) {
    $('#edit-error').textContent = '标题不能为空';
    return;
  }
  if ($('#save').disabled) return;
  const id = editing.id, remove = deleting;
  $('#save').disabled = true;
  try {
    if (remove) {
      await request('/' + id, 'DELETE');
      todos = todos.filter(t => t.id !== id);
    } else {
      const saved = await request('/' + id, 'PATCH', {title, color:edit.elements.color.value});
      todos = todos.map(t => t.id === id ? saved : t);
    }
    dialog.close();
    render();
    showNotice(remove ? '待办已删除' : '修改已保存');
  } catch (e) {
    $('#edit-error').textContent = errorText(e);
  } finally {
    $('#save').disabled = false;
  }
};
load();
