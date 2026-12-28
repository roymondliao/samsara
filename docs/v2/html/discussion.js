'use strict';

(() => {
  const documentId = document.querySelector('meta[name="document-id"]').content;
  const documentRevision = document.querySelector('meta[name="document-revision"]').content;
  const author = document.getElementById('author');
  const connection = document.getElementById('connection');
  const refreshButton = document.getElementById('refresh');
  const exportButton = document.getElementById('export');
  const containers = new Map();
  const kindLabels = { question: '問題', proposal: '提案', objection: '異議', support: '支持與理由' };
  let feedback = null;
  let loaded = false;
  let toastTimer;

  function element(tag, className, text) {
    const node = document.createElement(tag);
    if (className) node.className = className;
    if (text !== undefined) node.textContent = text;
    return node;
  }

  function readLocal(key) {
    try { return localStorage.getItem(`${documentId}:${key}`) || ''; }
    catch { return ''; }
  }

  function writeLocal(key, value) {
    try {
      if (value) localStorage.setItem(`${documentId}:${key}`, value);
      else localStorage.removeItem(`${documentId}:${key}`);
      return true;
    } catch { return false; }
  }

  function announce(text) {
    const toast = document.getElementById('announcement');
    toast.textContent = text;
    toast.hidden = false;
    clearTimeout(toastTimer);
    toastTimer = setTimeout(() => { toast.hidden = true; }, 6000);
  }

  function identity() { return author.value.trim() || 'Human'; }

  function messageId() {
    return crypto.randomUUID();
  }

  function formatDate(value) {
    const date = new Date(value);
    return Number.isNaN(date.valueOf()) ? value : date.toLocaleString('zh-TW', { dateStyle: 'short', timeStyle: 'short' });
  }

  async function api(path, options = {}) {
    const controller = new AbortController();
    const timeout = setTimeout(() => controller.abort(), 10000);
    try {
      const response = await fetch(path, { cache: 'no-store', ...options, signal: controller.signal });
      const data = await response.json();
      if (!response.ok) {
        const error = new Error(data.error || '請求失敗，請重試。');
        error.status = response.status;
        throw error;
      }
      if (data.document_id !== documentId || !Array.isArray(data.comments)) throw new Error('留言資料與本文件不符。');
      return data;
    } catch (error) {
      if (error.name === 'AbortError') throw new Error('儲存回應逾時。輸入仍保留；重新讀取可確認結果，再以相同內容重試。');
      throw error;
    } finally { clearTimeout(timeout); }
  }

  function acceptFeedback(data) {
    if (feedback && data.revision < feedback.revision) return;
    feedback = data;
    loaded = true;
    exportButton.disabled = false;
    connection.textContent = '已連線。提交後會保存至 docs/v2/html/feedback.json。';
    connection.classList.remove('error');
    document.getElementById('offline-help').hidden = true;
    render();
  }

  async function refresh() {
    refreshButton.disabled = true;
    try { acceptFeedback(await api('/api/feedback')); }
    catch (error) {
      connection.textContent = `無法讀取留言：${error.message} 請確認本機服務已啟動。`;
      connection.classList.add('error');
      document.getElementById('offline-help').hidden = false;
      if (!loaded) document.getElementById('feedback-summary').textContent = '尚未取得已儲存的留言。';
    } finally {
      refreshButton.disabled = false;
      updateSubmitButtons();
    }
  }

  function updateSubmitButtons() {
    for (const form of document.querySelectorAll('.comment-form, .reply-form')) {
      form.querySelector('button[type="submit"]').disabled = !loaded || form.dataset.busy === 'true';
    }
  }

  function setupDraft(textarea, key, notice) {
    textarea.value = readLocal(key);
    notice.textContent = textarea.value ? '已恢復本瀏覽器草稿，尚未提交。' : '尚未提交；輸入會暫存於本瀏覽器。';
    textarea.addEventListener('input', () => {
      notice.textContent = writeLocal(key, textarea.value)
        ? (textarea.value ? '草稿已暫存於本瀏覽器，尚未提交。' : '尚未提交；輸入會暫存於本瀏覽器。')
        : '此瀏覽器無法保存草稿，請先複製內容或立即提交。';
    });
  }

  function submissionForm(section, comment = null) {
    const key = comment ? `reply:${comment.id}` : `draft:${section.id}`;
    const form = element('form', comment ? 'reply-form' : 'comment-form');
    const inputId = comment ? `reply-${comment.id}` : `comment-${section.id}`;
    const label = element('label', '', comment ? '回覆這則留言' : '你的意見');
    label.htmlFor = inputId;
    const textarea = element('textarea');
    textarea.id = inputId;
    textarea.maxLength = 10000;
    textarea.required = true;
    textarea.placeholder = comment ? '補充依據、修訂結果或仍未解決的問題…' : '哪裡需要修正？你的理由、例子或期待是什麼？';
    const draftNotice = element('p', 'draft-note');
    setupDraft(textarea, key, draftNotice);
    const line = element('div', 'form-line');
    let kind;
    if (!comment) {
      kind = element('select');
      kind.setAttribute('aria-label', '意見類型');
      for (const [value, title] of Object.entries(kindLabels)) {
        const option = element('option', '', title);
        option.value = value;
        kind.append(option);
      }
      const savedKind = readLocal(`kind:${section.id}`);
      if (kindLabels[savedKind]) kind.value = savedKind;
      kind.addEventListener('change', () => writeLocal(`kind:${section.id}`, kind.value));
      line.append(kind);
    }
    line.append(element('small', '', comment ? '回覆會將已處理的討論重新開啟。' : `針對文件版本 ${documentRevision}`));
    const submit = element('button', 'primary', comment ? '送出回覆' : '儲存意見');
    submit.type = 'submit';
    submit.disabled = !loaded;
    line.append(submit);
    const status = element('p', 'form-status');
    status.setAttribute('role', 'status');
    form.append(label);
    let removeQuote;
    if (!comment) {
      const quoteBox = element('div', 'quote-preview');
      const quoteText = element('blockquote');
      removeQuote = element('button', 'link-button', '移除引用');
      removeQuote.type = 'button';
      quoteBox.append(element('span', 'quote-label', '引用原文'), quoteText, removeQuote);
      section.setAnchor = anchor => {
        section.anchor = anchor;
        writeLocal(`anchor:${section.id}`, anchor ? JSON.stringify(anchor) : '');
        quoteText.textContent = anchor ? anchor.quote : '';
        quoteBox.hidden = !anchor;
      };
      removeQuote.addEventListener('click', () => { section.setAnchor(null); textarea.focus(); });
      let saved = null;
      try { saved = JSON.parse(readLocal(`anchor:${section.id}`) || 'null'); } catch { /* An unreadable quote draft is dropped; the text draft remains. */ }
      section.setAnchor(saved && typeof saved.quote === 'string' && typeof saved.block_id === 'string' ? { block_id: saved.block_id, quote: saved.quote } : null);
      form.append(quoteBox);
    }
    form.append(textarea, draftNotice, line, status);
    form.addEventListener('submit', async event => {
      event.preventDefault();
      if (form.dataset.busy === 'true') return;
      if (!textarea.value.trim()) {
        status.textContent = '請先輸入意見。';
        status.classList.add('error');
        return;
      }
      const message = { body: textarea.value.trim(), author: identity(), document_revision: documentRevision };
      if (!comment) Object.assign(message, { section_id: section.id, section_title: section.title, kind: kind.value });
      if (!comment && section.anchor) message.anchor = section.anchor;
      const fingerprint = JSON.stringify(message);
      const requestKey = `request:${key}`;
      let previous = null;
      try { previous = JSON.parse(readLocal(requestKey) || 'null'); } catch { /* A draft is still usable without its prior request id. */ }
      const request = previous && previous.fingerprint === fingerprint ? previous : { id: messageId(), fingerprint };
      writeLocal(requestKey, JSON.stringify(request));
      message.id = request.id;
      form.dataset.busy = 'true';
      submit.disabled = true;
      textarea.disabled = true;
      if (kind) kind.disabled = true;
      if (removeQuote) removeQuote.disabled = true;
      status.textContent = '正在寫入本機檔案…';
      status.classList.remove('error');
      try {
        const path = comment ? `/api/comments/${comment.id}/replies` : '/api/comments';
        const data = await api(path, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(message) });
        writeLocal(key, '');
        writeLocal(requestKey, '');
        textarea.value = '';
        if (!comment) section.setAnchor(null);
        draftNotice.textContent = '內容已提交，草稿已清除。';
        status.textContent = '已儲存到 feedback.json。';
        acceptFeedback(data);
        announce(comment ? '回覆已儲存，討論保持開啟。' : '意見已儲存，下次 AI 可從 feedback.json 讀取。');
      } catch (error) {
        status.textContent = `未確認儲存成功：${error.message} 輸入內容已保留。`;
        status.classList.add('error');
      } finally {
        form.dataset.busy = 'false';
        submit.disabled = !loaded;
        textarea.disabled = false;
        if (kind) kind.disabled = false;
        if (removeQuote) removeQuote.disabled = false;
      }
    });
    return form;
  }

  const editDialog = element('dialog', 'edit-dialog');
  editDialog.setAttribute('aria-labelledby', 'edit-title');
  const editTitle = element('h2', '', '編輯留言');
  editTitle.id = 'edit-title';
  const editContext = element('p', 'draft-note');
  const editForm = element('form', 'edit-form');
  const kindLabel = element('label', '', '留言類型');
  kindLabel.htmlFor = 'edit-kind';
  const editKind = element('select');
  editKind.id = 'edit-kind';
  for (const [value, title] of Object.entries(kindLabels)) {
    const option = element('option', '', title);
    option.value = value;
    editKind.append(option);
  }
  const bodyLabel = element('label', '', '留言內容');
  bodyLabel.htmlFor = 'edit-body';
  const editBody = element('textarea');
  editBody.id = 'edit-body';
  editBody.required = true;
  editBody.maxLength = 10000;
  const editNote = element('p', 'draft-note');
  const editStatus = element('p', 'form-status');
  editStatus.setAttribute('role', 'status');
  const latestContent = element('div', 'edit-latest');
  latestContent.hidden = true;
  const loadLatest = element('button', '', '載入最新版本');
  loadLatest.type = 'button';
  loadLatest.hidden = true;
  const editActions = element('div', 'edit-actions');
  const cancelEdit = element('button', '', '取消');
  cancelEdit.type = 'button';
  const saveEdit = element('button', 'primary', '儲存修改');
  saveEdit.type = 'submit';
  editActions.append(cancelEdit, saveEdit);
  editForm.append(kindLabel, editKind, bodyLabel, editBody, editNote, latestContent, loadLatest, editStatus, editActions);
  editDialog.append(editTitle, editContext, editForm);
  document.body.append(editDialog);
  let editState = null;
  let editingBusy = false;

  function storeEditDraft() {
    if (!editState) return;
    const ok = writeLocal(editState.key, JSON.stringify({ body: editBody.value, kind: editKind.value, expected_version: editState.version }));
    editNote.textContent = ok ? '修改草稿已暫存於本瀏覽器。取消會捨棄草稿。' : '草稿無法暫存，請先複製內容或立即儲存。';
  }
  editBody.addEventListener('input', storeEditDraft);
  editKind.addEventListener('change', storeEditDraft);

  function openEditor(comment, reply = null) {
    const message = reply || comment;
    const key = `edit:${comment.id}:${reply ? reply.id : 'comment'}`;
    let draft;
    try { draft = JSON.parse(readLocal(key) || 'null'); } catch { draft = null; }
    if (!draft || typeof draft.body !== 'string' || !Number.isInteger(draft.expected_version) || (!reply && !kindLabels[draft.kind])) draft = null;
    editState = { commentId: comment.id, replyId: reply?.id, version: draft ? draft.expected_version : comment.version, key };
    editTitle.textContent = reply ? '編輯回覆' : '編輯留言';
    bodyLabel.textContent = reply ? '回覆內容' : '留言內容';
    kindLabel.hidden = editKind.hidden = Boolean(reply);
    editBody.value = draft ? draft.body : message.body;
    editKind.value = draft ? draft.kind : comment.kind;
    editContext.textContent = '儲存會保留修改前的紀錄，並重新開啟已處理的討論。';
    editNote.textContent = draft ? '已恢復尚未儲存的修改。取消會捨棄草稿。' : '原留言與回覆都會保留；只有按下儲存才會更新內容。';
    editStatus.textContent = '';
    editStatus.classList.remove('error');
    latestContent.hidden = true;
    loadLatest.hidden = editState.version === comment.version;
    if (!loadLatest.hidden) {
      editStatus.textContent = '這份草稿開始後，討論已有更新。請先載入最新版本比較；草稿不會被取代。';
      editStatus.classList.add('error');
    }
    editDialog.showModal();
    (reply ? editBody : editKind).focus();
  }

  function closeEditor() {
    if (editingBusy) return;
    if (editState) writeLocal(editState.key, '');
    editDialog.close();
    editState = null;
  }
  cancelEdit.addEventListener('click', closeEditor);
  editDialog.addEventListener('cancel', event => { event.preventDefault(); closeEditor(); });

  loadLatest.addEventListener('click', async () => {
    loadLatest.disabled = true;
    try {
      const data = await api('/api/feedback');
      const comment = data.comments.find(item => item.id === editState.commentId);
      const message = editState.replyId ? comment?.replies.find(item => item.id === editState.replyId) : comment;
      if (!message) throw new Error('原留言已不存在。請先複製修改內容，再重新讀取頁面。');
      acceptFeedback(data);
      editState.version = comment.version;
      latestContent.replaceChildren(element('strong', '', '目前已儲存的內容'), element('p', 'message-body', message.body));
      if (!editState.replyId) latestContent.prepend(element('p', 'thread-kind', kindLabels[comment.kind]));
      latestContent.hidden = false;
      loadLatest.hidden = true;
      storeEditDraft();
      editStatus.textContent = '已載入最新版本。你的修改仍保留在輸入框，請比較後再儲存。';
      editStatus.classList.remove('error');
    } catch (error) {
      editStatus.textContent = error.message;
      editStatus.classList.add('error');
    } finally { loadLatest.disabled = false; }
  });

  editForm.addEventListener('submit', async event => {
    event.preventDefault();
    if (editingBusy) return;
    if (!editBody.value.trim()) {
      editStatus.textContent = '內容不能為空白。';
      editStatus.classList.add('error');
      return;
    }
    storeEditDraft();
    editingBusy = true;
    for (const control of editForm.querySelectorAll('button, textarea, select')) control.disabled = true;
    const payload = { body: editBody.value.trim(), expected_version: editState.version, author: identity(), document_revision: documentRevision };
    if (!editState.replyId) payload.kind = editKind.value;
    const path = `/api/comments/${editState.commentId}${editState.replyId ? '/replies/' + editState.replyId : ''}/edit`;
    editStatus.textContent = '正在儲存修改…';
    editStatus.classList.remove('error');
    try {
      const data = await api(path, { method: 'PATCH', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(payload) });
      writeLocal(editState.key, '');
      acceptFeedback(data);
      editDialog.close();
      editState = null;
      announce('修改已儲存，原內容可在「修改紀錄」中查看。');
    } catch (error) {
      editStatus.textContent = `未確認儲存成功：${error.message} 修改草稿已保留。`;
      editStatus.classList.add('error');
      loadLatest.hidden = false;
    } finally {
      editingBusy = false;
      for (const control of editForm.querySelectorAll('button, textarea, select')) control.disabled = false;
    }
  });

  function historyView(message) {
    if (!message.edit_history?.length) return null;
    const wrapper = element('div');
    wrapper.append(element('p', 'edited-note', `已編輯 · ${formatDate(message.edited_at)} · ${message.edited_by}`));
    const history = element('details', 'edit-history');
    history.append(element('summary', '', `修改紀錄（${message.edit_history.length}）`));
    for (const previous of [...message.edit_history].reverse()) {
      const entry = element('div', 'edit-history-entry');
      entry.append(element('p', 'draft-note', `${formatDate(previous.edited_at)} · ${previous.editor} 修改前的內容`));
      if (previous.kind) entry.append(element('span', 'thread-kind', kindLabels[previous.kind] || previous.kind));
      entry.append(element('p', 'message-body', previous.body));
      history.append(entry);
    }
    wrapper.append(history);
    return wrapper;
  }

  function renderThread(comment, section) {
    const thread = element('article', `thread ${comment.status === 'resolved' ? 'resolved' : ''}`);
    thread.dataset.commentId = comment.id;
    const heading = element('div', 'thread-top');
    heading.append(element('span', 'thread-author', comment.author), element('span', 'thread-kind', kindLabels[comment.kind] || comment.kind));
    const time = element('time', '', formatDate(comment.created_at));
    time.dateTime = comment.created_at;
    heading.append(time, element('span', `thread-state ${comment.status === 'resolved' ? 'done' : ''}`, comment.status === 'resolved' ? '已處理' : '待討論'));
    const version = element('div', `thread-version ${comment.document_revision !== documentRevision ? 'old' : ''}`, `留言版本 ${comment.document_revision}${comment.document_revision !== documentRevision ? ' · 針對較早或不同版本，請對照原意' : ''}`);
    thread.append(heading, version);
    if (comment.anchor) {
      const quote = element('button', 'thread-quote');
      quote.type = 'button';
      quote.append(element('span', 'quote-label', '引用原文 · 點擊跳到原文'), element('span', 'quote-text', comment.anchor.quote));
      quote.addEventListener('click', () => jumpToAnchor(comment.anchor, section.id));
      thread.append(quote);
    }
    thread.append(element('p', 'message-body', comment.body));
    const commentHistory = historyView(comment);
    if (commentHistory) thread.append(commentHistory);
    for (const reply of comment.replies) {
      const block = element('div', 'reply');
      block.append(element('div', 'thread-top', `${reply.author} · ${formatDate(reply.created_at)} · ${reply.document_revision}`), element('p', 'message-body', reply.body));
      const replyHistory = historyView(reply);
      if (replyHistory) block.append(replyHistory);
      const editReply = element('button', 'link-button', '編輯回覆');
      editReply.type = 'button';
      editReply.addEventListener('click', () => openEditor(comment, reply));
      block.append(editReply);
      thread.append(block);
    }
    const actions = element('div', 'thread-actions');
    const replyButton = element('button', 'link-button', '回覆');
    replyButton.type = 'button';
    replyButton.setAttribute('aria-expanded', 'false');
    const replyPanel = element('div');
    replyPanel.hidden = !readLocal(`reply:${comment.id}`);
    replyButton.setAttribute('aria-expanded', String(!replyPanel.hidden));
    replyPanel.append(submissionForm(section, comment));
    replyButton.addEventListener('click', () => {
      replyPanel.hidden = !replyPanel.hidden;
      replyButton.setAttribute('aria-expanded', String(!replyPanel.hidden));
      if (!replyPanel.hidden) replyPanel.querySelector('textarea').focus();
    });
    const statusButton = element('button', 'link-button', comment.status === 'resolved' ? '重新開啟' : '標記已處理');
    statusButton.type = 'button';
    const statusMessage = element('p', 'form-status');
    statusMessage.setAttribute('role', 'status');
    statusButton.addEventListener('click', async () => {
      statusButton.disabled = true;
      try {
        acceptFeedback(await api(`/api/comments/${comment.id}`, { method: 'PATCH', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ status: comment.status === 'resolved' ? 'open' : 'resolved', expected_version: comment.version, author: identity(), document_revision: documentRevision }) }));
        announce('討論狀態已儲存。');
      } catch (error) {
        statusMessage.textContent = error.message;
        statusMessage.classList.add('error');
        statusButton.disabled = false;
      }
    });
    const editButton = element('button', 'link-button', '編輯留言');
    editButton.type = 'button';
    editButton.addEventListener('click', () => openEditor(comment));
    actions.append(replyButton, editButton, statusButton);
    thread.append(actions, statusMessage, replyPanel);
    return thread;
  }

  function render() {
    if (!feedback) return;
    for (const [id, section] of containers) {
      const comments = feedback.comments.filter(comment => comment.section_id === id)
        .reverse().sort((a, b) => Date.parse(b.created_at) - Date.parse(a.created_at));
      const open = comments.filter(comment => comment.status === 'open').length;
      section.count.textContent = section.stubCount.textContent = `${comments.length} 則 · ${open} 待討論`;
      const badge = document.querySelector(`[data-count="${id}"]`);
      badge.textContent = String(open);
      badge.dataset.empty = String(open === 0);
      const oldThreads = new Map(Array.from(section.list.querySelectorAll('.thread')).map(thread => [thread.dataset.commentId, thread]));
      section.list.querySelector('.empty-comments')?.remove();
      for (const [index, comment] of comments.entries()) {
        const prior = oldThreads.get(comment.id);
        let thread = prior;
        if (!prior || prior.dataset.version !== String(comment.version)) {
          thread = renderThread(comment, section);
          thread.dataset.version = String(comment.version);
          if (prior) prior.replaceWith(thread);
        }
        const position = section.list.children[index] || null;
        if (position !== thread) section.list.insertBefore(thread, position);
        oldThreads.delete(comment.id);
      }
      for (const old of oldThreads.values()) old.remove();
      if (!comments.length) section.list.append(element('p', 'empty-comments', '還沒有留言。可以先記下你的問題、不同意的地方或具體例子。'));
    }
    const unknown = feedback.comments.filter(comment => !containers.has(comment.section_id));
    const open = feedback.comments.filter(comment => comment.status === 'open').length;
    document.getElementById('feedback-summary').textContent = `${feedback.comments.length} 則意見 · ${open} 待討論 · ${feedback.comments.length - open} 已處理${unknown.length ? ` · ${unknown.length} 則屬於已移除章節，請匯出檢閱` : ''}。`;
    panelToggle.textContent = `留言欄 · ${open} 待討論`;
    updateSubmitButtons();
  }

  // One side panel holds every section's discussion; only the active section is shown.
  const panel = element('aside', 'comment-panel');
  panel.id = 'comment-panel';
  panel.setAttribute('aria-label', '留言欄');
  const panelTop = element('div', 'panel-top');
  const panelSelectLabel = element('label', 'visually-hidden', '切換討論章節');
  panelSelectLabel.htmlFor = 'panel-section';
  const panelSelect = element('select');
  panelSelect.id = 'panel-section';
  const closePanel = element('button', 'link-button', '關閉');
  closePanel.type = 'button';
  closePanel.setAttribute('aria-label', '關閉留言欄');
  panelTop.append(panelSelectLabel, panelSelect, closePanel);
  const followLabel = element('label', 'panel-follow');
  const followBox = element('input');
  followBox.type = 'checkbox';
  followBox.id = 'panel-follow';
  followBox.checked = true;
  followLabel.append(followBox, document.createTextNode('跟隨閱讀位置'));
  const panelHint = element('p', 'panel-hint', '在內文選取文字，可引用該段落留言。開始輸入後，留言欄會停在目前章節。');
  const panelHead = element('div', 'panel-head');
  panelHead.append(panelTop, followLabel, panelHint);
  const panelBody = element('div', 'panel-body');
  panel.append(panelHead, panelBody);
  const panelToggle = element('button', 'panel-toggle', '留言欄');
  panelToggle.type = 'button';
  panelToggle.setAttribute('aria-controls', panel.id);
  const quoteButton = element('button', 'quote-button', '引用並留言');
  quoteButton.type = 'button';
  quoteButton.hidden = true;
  document.body.append(panel, panelToggle, quoteButton);

  for (const topic of document.querySelectorAll('[data-section]')) {
    const number = topic.querySelector('.section-heading > span')?.textContent.trim() || '';
    const section = { id: topic.id, title: topic.querySelector('h2').textContent, number, anchor: null };
    const body = element('section', 'panel-section');
    body.id = `discussion-${section.id}`;
    body.dataset.for = section.id;
    body.hidden = true;
    const heading = element('h2', 'panel-title', `${number} ${section.title}`);
    heading.id = `discussion-${section.id}-title`;
    body.setAttribute('aria-labelledby', heading.id);
    section.count = element('p', 'discussion-summary-count', '尚未載入');
    section.list = element('div', 'comment-list');
    section.list.append(element('p', 'empty-comments', '使用本機服務後即可儲存留言。'));
    body.append(heading, section.count, submissionForm(section), element('p', 'comment-order', '留言依建立時間由新到舊排列。'), section.list);
    panelBody.append(body);
    section.panel = body;
    const stub = element('button', 'discussion-open');
    stub.type = 'button';
    stub.setAttribute('aria-controls', panel.id);
    section.stubCount = element('span', 'discussion-summary-count', '尚未載入');
    stub.append(element('span', 'discussion-open-title', '本節討論'), section.stubCount, element('span', 'discussion-open-hint', '在留言欄開啟 →'));
    stub.addEventListener('click', () => {
      setFollow(false);
      showSection(section.id);
      openPanel(true);
      (dockQuery.matches ? document.getElementById(`comment-${section.id}`) : panelSelect).focus({ preventScroll: true });
    });
    topic.querySelector('.discussion').append(stub);
    const option = element('option', '', `${number} ${section.title}`);
    option.value = section.id;
    panelSelect.append(option);
    containers.set(section.id, section);
  }

  const dockQuery = matchMedia('(min-width: 1280px)');
  let activeId = null;
  let follow = true;

  function showSection(id) {
    if (!containers.has(id) || id === activeId) return;
    activeId = id;
    for (const [key, section] of containers) section.panel.hidden = key !== id;
    panelSelect.value = id;
    panelBody.scrollTop = 0;
  }

  function setFollow(value) {
    follow = value;
    followBox.checked = value;
  }

  function openPanel(open) {
    document.body.classList.toggle('panel-open', open);
    panel.inert = !open;
    panelToggle.setAttribute('aria-expanded', String(open));
    if (dockQuery.matches) writeLocal('panel-closed', open ? '' : '1');
  }

  panelSelect.addEventListener('change', () => { setFollow(false); showSection(panelSelect.value); });
  followBox.addEventListener('change', () => { setFollow(followBox.checked); if (follow) highlight(); });
  panel.addEventListener('focusin', event => { if (event.target.matches('textarea')) setFollow(false); });
  closePanel.addEventListener('click', () => { openPanel(false); panelToggle.focus(); });
  panelToggle.addEventListener('click', () => { openPanel(true); panelSelect.focus(); });
  document.addEventListener('keydown', event => {
    if (event.key === 'Escape' && !dockQuery.matches && document.body.classList.contains('panel-open') && !editDialog.open) {
      openPanel(false);
      panelToggle.focus();
    }
  });
  dockQuery.addEventListener('change', () => openPanel(dockQuery.matches && !readLocal('panel-closed')));
  openPanel(dockQuery.matches && !readLocal('panel-closed'));

  // Quoting: select text in a section, then attach it to that section's new comment.
  const normalize = text => text.replace(/\s+/g, ' ').trim();
  let pendingQuote = null;
  let quoteScheduled = false;

  function owner(node) { return node && (node.nodeType === Node.ELEMENT_NODE ? node : node.parentElement); }

  function selectionAnchor() {
    const selection = getSelection();
    if (!selection || selection.isCollapsed || !selection.rangeCount) return null;
    const range = selection.getRangeAt(0);
    const topic = owner(range.startContainer)?.closest('[data-section]');
    if (!topic || topic !== owner(range.endContainer)?.closest('[data-section]') || !containers.has(topic.id)) return null;
    const common = owner(range.commonAncestorContainer);
    if (common.closest('.discussion, input, textarea, select, button')) return null;
    const quote = normalize(selection.toString()).slice(0, 500);
    if (!quote) return null;
    let block = common.closest('[id]');
    if (!block || !topic.contains(block) || !/^[A-Za-z][A-Za-z0-9_-]{0,119}$/.test(block.id)) block = topic;
    return { sectionId: topic.id, anchor: { block_id: block.id, quote }, rect: range.getBoundingClientRect() };
  }

  function placeQuoteButton() {
    quoteScheduled = false;
    pendingQuote = selectionAnchor();
    quoteButton.hidden = !pendingQuote;
    if (!pendingQuote) return;
    const width = quoteButton.offsetWidth;
    const left = Math.max(8, Math.min(pendingQuote.rect.left, document.documentElement.clientWidth - width - 8));
    quoteButton.style.left = `${left + scrollX}px`;
    quoteButton.style.top = `${pendingQuote.rect.bottom + scrollY + 8}px`;
  }

  document.addEventListener('selectionchange', () => {
    if (!quoteScheduled) { quoteScheduled = true; requestAnimationFrame(placeQuoteButton); }
  });
  quoteButton.addEventListener('mousedown', event => event.preventDefault());
  quoteButton.addEventListener('click', () => {
    if (!pendingQuote) return;
    const section = containers.get(pendingQuote.sectionId);
    setFollow(false);
    showSection(section.id);
    openPanel(true);
    section.setAnchor(pendingQuote.anchor);
    getSelection().removeAllRanges();
    quoteButton.hidden = true;
    document.getElementById(`comment-${section.id}`).focus({ preventScroll: true });
  });

  // Whitespace is ignored on both sides: selections across table cells or
  // paragraphs add separators that the underlying text nodes do not contain.
  function textRange(root, quote) {
    const target = quote.replace(/\s+/g, '');
    if (!target) return null;
    const walker = document.createTreeWalker(root, NodeFilter.SHOW_TEXT);
    const positions = [];
    let text = '';
    for (let node = walker.nextNode(); node; node = walker.nextNode()) {
      const value = node.nodeValue;
      for (let index = 0; index < value.length; index += 1) {
        if (/\s/.test(value[index])) continue;
        text += value[index];
        positions.push([node, index]);
      }
    }
    const start = text.indexOf(target);
    if (start < 0) return null;
    const [startNode, startOffset] = positions[start];
    const [endNode, endOffset] = positions[start + target.length - 1];
    const range = document.createRange();
    range.setStart(startNode, startOffset);
    range.setEnd(endNode, endOffset + 1);
    return range;
  }

  let flashTimer;
  function jumpToAnchor(anchor, sectionId) {
    const topic = document.getElementById(sectionId);
    let block = document.getElementById(anchor.block_id);
    if (!block || !topic.contains(block)) block = topic;
    const range = textRange(block, anchor.quote) || (block !== topic ? textRange(topic, anchor.quote) : null);
    for (let details = owner(range ? range.startContainer : block).closest('details'); details; details = details.parentElement.closest('details')) details.open = true;
    setFollow(false);
    if (!dockQuery.matches) openPanel(false);
    const rect = (range || block).getBoundingClientRect();
    window.scrollTo({ top: scrollY + rect.top - innerHeight / 3 });
    clearTimeout(flashTimer);
    document.querySelector('.quote-flash')?.classList.remove('quote-flash');
    if (range && window.CSS?.highlights && typeof Highlight === 'function') {
      CSS.highlights.set('comment-quote', new Highlight(range));
      flashTimer = setTimeout(() => CSS.highlights.delete('comment-quote'), 4000);
    } else {
      block.classList.add('quote-flash');
      flashTimer = setTimeout(() => block.classList.remove('quote-flash'), 4000);
    }
    if (!range) announce('原文已修改，找不到引用的句子；已跳到所在區塊。');
  }

  author.value = readLocal('author') || 'Human';
  author.addEventListener('input', () => writeLocal('author', author.value));
  refreshButton.addEventListener('click', refresh);
  exportButton.addEventListener('click', async () => {
    exportButton.disabled = true;
    try {
      const data = await api('/api/feedback');
      acceptFeedback(data);
      const blob = new Blob([JSON.stringify(data, null, 2) + '\n'], { type: 'application/json' });
      const url = URL.createObjectURL(blob);
      const link = element('a');
      link.href = url;
      link.download = `samsara-v2-feedback-${new Date().toISOString().slice(0, 10)}.json`;
      document.body.append(link);
      link.click();
      link.remove();
      setTimeout(() => URL.revokeObjectURL(url), 1000);
      announce('已匯出儲存的留言；未送出的草稿不包含在內。');
    } catch (error) { announce(`匯出失敗：${error.message}`); }
    finally { exportButton.disabled = !loaded; }
  });

  const printButton = document.getElementById('print');
  printButton.hidden = false;
  printButton.addEventListener('click', () => window.print());
  let closedDetails = [];
  window.addEventListener('beforeprint', () => {
    closedDetails = [...new Set([...closedDetails, ...document.querySelectorAll('details.coverage:not([open]), details.reference:not([open])')])];
    closedDetails.forEach(detail => { detail.open = true; });
  });
  window.addEventListener('afterprint', () => {
    closedDetails.forEach(detail => { detail.open = false; });
    closedDetails = [];
  });

  const links = Array.from(document.querySelectorAll('nav a'));
  const topics = Array.from(document.querySelectorAll('[data-section]'));
  let scheduled = false;
  function highlight() {
    const active = topics.filter(topic => topic.getBoundingClientRect().top <= 170).pop() || topics[0];
    for (const link of links) {
      if (link.hash === '#' + active.id) link.setAttribute('aria-current', 'location');
      else link.removeAttribute('aria-current');
    }
    if (follow) showSection(active.id);
    scheduled = false;
  }
  window.addEventListener('scroll', () => {
    if (!scheduled) { scheduled = true; requestAnimationFrame(highlight); }
  }, { passive: true });
  highlight();
  if (location.protocol === 'file:') {
    connection.textContent = '唯讀模式：請啟動本機服務後留言。';
    document.getElementById('feedback-summary').textContent = '草稿只保存在本瀏覽器；啟動服務後請在本機網址提交。';
    document.getElementById('offline-help').hidden = false;
  } else refresh();
})();
