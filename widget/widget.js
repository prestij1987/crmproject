/**
 * CRM Messenger Connector — встраиваемый JS-виджет чата.
 *
 * Использование в любой CRM:
 *   <link rel="stylesheet" href="widget.css">
 *   <div id="cmc-root"></div>
 *   <script src="widget.js"></script>
 *   <script>
 *     new CMCWidget({
 *       mount: '#cmc-root',
 *       apiBase: 'https://connector.example.com',
 *       apiKey: 'ВАШ_API_KEY',              // см. .env -> API_KEY
 *       crmContactId: 'contact-12345',       // ID текущего контакта в CRM
 *       pollIntervalMs: 4000
 *     });
 *   </script>
 *
 * ВАЖНО про безопасность: в проде не кладите apiKey в публичный фронтенд CRM.
 * Правильная схема — виджет обращается к своему бэкенду CRM (тонкий прокси),
 * а уже бэкенд CRM ходит к модулю с apiKey, который не виден в браузере.
 * Прямой вызов из браузера ниже показан для простоты и локальной разработки.
 */
class CMCWidget {
  constructor(opts) {
    this.apiBase = opts.apiBase.replace(/\/$/, "");
    this.apiKey = opts.apiKey;
    this.crmContactId = opts.crmContactId;
    this.pollIntervalMs = opts.pollIntervalMs || 4000;
    this.root = document.querySelector(opts.mount);
    this.conversation = null;
    this.channel = "telegram";
    this._render();
    this._init();
  }

  _headers(extra = {}) {
    return { "X-API-Key": this.apiKey, ...extra };
  }

  async _init() {
    const list = await this._api(`/api/conversations/by-contact/${encodeURIComponent(this.crmContactId)}`);
    this.conversation = list && list[0] ? list[0] : null;
    await this._loadMessages();
    this._startPolling();
  }

  async _api(path, options = {}) {
    const res = await fetch(this.apiBase + path, {
      ...options,
      headers: this._headers(options.headers || {}),
    });
    if (!res.ok) throw new Error(`API error ${res.status}`);
    return res.json();
  }

  _render() {
    this.root.innerHTML = `
      <div class="cmc-widget">
        <div class="cmc-header">
          <span>Мессенджер</span>
          <select class="cmc-channel-select">
            <option value="telegram">Telegram</option>
            <option value="max">MAX</option>
          </select>
        </div>
        <div class="cmc-messages"><div class="cmc-empty">Загрузка...</div></div>
        <div class="cmc-input-row">
          <label>📎<input type="file" accept=".jpg,.jpeg,.png,.doc,.docx,.pdf"></label>
          <input type="text" placeholder="Написать сообщение...">
          <button>Отправить</button>
        </div>
      </div>`;

    this.messagesEl = this.root.querySelector(".cmc-messages");
    this.inputEl = this.root.querySelector('input[type=text]');
    this.fileEl = this.root.querySelector('input[type=file]');
    this.channelSelect = this.root.querySelector(".cmc-channel-select");

    this.channelSelect.addEventListener("change", (e) => (this.channel = e.target.value));
    this.root.querySelector("button").addEventListener("click", () => this._sendText());
    this.inputEl.addEventListener("keydown", (e) => { if (e.key === "Enter") this._sendText(); });
    this.fileEl.addEventListener("change", () => this._sendFile());
  }

  async _loadMessages() {
    if (!this.conversation) {
      this.messagesEl.innerHTML = '<div class="cmc-empty">Пока нет ни одного диалога с этим контактом. Первое сообщение можно отправить после того, как клиент напишет боту в Telegram или MAX (либо укажите chat_id вручную через API).</div>';
      return;
    }
    const messages = await this._api(`/api/conversations/${this.conversation.id}/messages`);
    this._renderMessages(messages);
  }

  _renderMessages(messages) {
    this.messagesEl.innerHTML = "";
    if (!messages.length) {
      this.messagesEl.innerHTML = '<div class="cmc-empty">Сообщений пока нет</div>';
      return;
    }
    for (const m of messages) {
      const div = document.createElement("div");
      div.className = `cmc-msg ${m.direction}`;
      let html = "";
      if (m.text) html += this._escape(m.text);
      if (m.file_path) {
        const fname = m.file_name || "файл";
        html += `<a class="cmc-file" href="${this.apiBase}/files/${m.file_path.split("/").pop()}" target="_blank">📎 ${this._escape(fname)}</a>`;
      }
      html += `<div class="cmc-status">${m.direction === "out" ? m.status : ""}</div>`;
      div.innerHTML = html;
      this.messagesEl.appendChild(div);
    }
    this.messagesEl.scrollTop = this.messagesEl.scrollHeight;
  }

  _escape(str) {
    const d = document.createElement("div");
    d.textContent = str;
    return d.innerHTML;
  }

  async _sendText() {
    const text = this.inputEl.value.trim();
    if (!text || !this.conversation) return;
    this.inputEl.value = "";
    await this._api("/api/send", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ channel: this.conversation.channel, chat_id: this.conversation.external_chat_id, text }),
    });
    await this._loadMessages();
  }

  async _sendFile() {
    const file = this.fileEl.files[0];
    if (!file || !this.conversation) return;
    // В демо-версии предполагается, что у CRM уже есть публичная ссылка на файл
    // (например, после загрузки файла в саму CRM). Здесь эта ссылка передаётся модулю,
    // который скачивает файл и пересылает его в мессенджер.
    const fileUrl = await this._uploadToCrmStorageStub(file);
    const isImage = /\.(jpe?g|png)$/i.test(file.name);
    await this._api("/api/send", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        channel: this.conversation.channel,
        chat_id: this.conversation.external_chat_id,
        file_url: fileUrl,
        file_type: isImage ? "image" : "document",
      }),
    });
    this.fileEl.value = "";
    await this._loadMessages();
  }

  async _uploadToCrmStorageStub(file) {
    // ЗАМЕНИТЕ на реальную загрузку файла в хранилище вашей CRM,
    // которая возвращает публичный (или временный) URL на файл.
    throw new Error("Реализуйте _uploadToCrmStorageStub: загрузка файла в вашу CRM и возврат ссылки на него");
  }

  _startPolling() {
    setInterval(() => this._loadMessages().catch(() => {}), this.pollIntervalMs);
  }
}

if (typeof module !== "undefined") module.exports = CMCWidget;
