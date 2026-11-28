const PDFJS_VERSION = "3.11.174";

const styles = `
  :host {
    display: block;
    height: 100%;
    min-height: 480px;
    color: #202938;
    font: 14px/1.5 Inter, -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
  }
  * { box-sizing: border-box; }
  button { font: inherit; cursor: pointer; }
  .shell {
    height: 100%;
    min-height: 0;
    display: grid;
    grid-template-columns: 250px minmax(0, 1fr);
    gap: 14px;
  }
  .panel {
    background: #fff;
    border: 1px solid #e6eaf0;
    border-radius: 13px;
    box-shadow: 0 8px 28px rgba(29,45,75,.06);
    min-height: 0;
    overflow: hidden;
  }
  .sidebar { display: flex; flex-direction: column; }
  .side-head { padding: 17px 17px 13px; border-bottom: 1px solid #edf0f4; }
  .eyebrow { color: #9aa4b3; font-size: 10px; font-weight: 700; letter-spacing: 1.1px; }
  .side-title { margin-top: 4px; font-size: 15px; font-weight: 700; }
  .toc { padding: 9px; overflow: auto; }
  .empty-toc { padding: 24px 12px; color: #8994a4; text-align: center; font-size: 12px; }
  .toc-item {
    width: 100%;
    display: flex;
    align-items: flex-start;
    gap: 8px;
    border: 0;
    border-radius: 7px;
    background: transparent;
    color: #536174;
    padding: 8px 9px;
    margin: 2px 0;
    text-align: left;
  }
  .toc-item:hover { background: #f5f7fb; }
  .toc-item.active { background: #edf3ff; color: #356df3; font-weight: 650; }
  .toc-item.level-2 { padding-left: 22px; font-size: 13px; }
  .toc-item.level-3 { padding-left: 35px; font-size: 12px; }
  .toc-label { flex: 1; }
  .toc-page { color: #9aa4b3; font-size: 11px; white-space: nowrap; }
  .reader { display: flex; flex-direction: column; position: relative; }
  .toolbar {
    height: 52px;
    flex: 0 0 52px;
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 12px;
    padding: 0 15px;
    border-bottom: 1px solid #edf0f4;
  }
  .filename { min-width: 0; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; font-weight: 650; }
  .controls { display: flex; align-items: center; gap: 7px; color: #7b8798; white-space: nowrap; }
  .control { padding: 6px 9px; border: 1px solid #e6eaf0; border-radius: 7px; background: #fff; color: #536174; }
  .control:disabled { opacity: .4; cursor: not-allowed; }
  .upload { padding: 8px 12px; border: 0; border-radius: 8px; background: #356df3; color: #fff; font-weight: 650; }
  .upload:hover { background: #2459d8; }
  .pages { flex: 1; min-height: 0; overflow: auto; padding: 22px 16px 45px; background: #f0f2f6; }
  .page-slot { position: relative; margin: 0 auto 20px; }
  .page {
    position: absolute;
    top: 0;
    left: 0;
    background: #fff;
    box-shadow: 0 3px 15px rgba(26,39,60,.09);
    overflow: hidden;
    transform-origin: top left;
  }
  .page canvas { display: block; }
  .textLayer {
    position: absolute;
    inset: 0;
    overflow: hidden;
    opacity: 1;
    line-height: 1;
    text-size-adjust: none;
    forced-color-adjust: none;
    transform-origin: 0 0;
    z-index: 2;
    user-select: text;
    -webkit-user-select: text;
  }
  .textLayer span, .textLayer br {
    color: transparent;
    position: absolute;
    white-space: pre;
    cursor: text;
    transform-origin: 0% 0%;
  }
  .textLayer span::selection { background: rgba(53,109,243,.32); }
  .textLayer ::selection { background: rgba(53,109,243,.32); }
  .page-no { position: absolute; right: 15px; bottom: 9px; color: #a0a8b5; font-size: 10px; pointer-events: none; }
  .welcome {
    height: 100%;
    min-height: 390px;
    display: flex;
    flex-direction: column;
    justify-content: center;
    align-items: center;
    text-align: center;
    padding: 28px;
    color: #7b8798;
  }
  .welcome-icon {
    width: 58px;
    height: 58px;
    display: grid;
    place-items: center;
    border-radius: 17px;
    background: #edf3ff;
    color: #356df3;
    font-size: 26px;
    margin-bottom: 15px;
  }
  .welcome h2 { color: #202938; font-size: 19px; margin: 0 0 7px; }
  .welcome p { max-width: 390px; margin: 0 0 18px; font-size: 13px; }
  .small { color: #a0a8b5; font-size: 11px; }
  .selection-menu {
    position: absolute;
    z-index: 20;
    display: none;
    gap: 4px;
    padding: 5px;
    background: #202938;
    border-radius: 9px;
    box-shadow: 0 8px 25px rgba(0,0,0,.2);
    transform: translate(-50%, -115%);
    pointer-events: auto;
  }
  .selection-menu button {
    border: 0;
    border-radius: 6px;
    padding: 7px 10px;
    color: #fff;
    background: transparent;
    font-size: 12px;
    font-weight: 650;
    white-space: nowrap;
  }
  .selection-menu button:hover { background: rgba(255,255,255,.15); }
  .selection-menu .translate { color: #c7d7ff; }
  .selection-menu .context { color: #e0d0ff; }
  .status {
    position: absolute;
    left: 50%;
    bottom: 14px;
    transform: translateX(-50%);
    display: none;
    max-width: 85%;
    padding: 8px 12px;
    border-radius: 8px;
    background: #202938;
    color: #fff;
    font-size: 11px;
    box-shadow: 0 5px 18px rgba(0,0,0,.15);
    z-index: 30;
  }
  .status.show { display: block; }
  @media(max-width: 760px) {
    .shell { grid-template-columns: 190px minmax(0,1fr); gap: 8px; }
    .toolbar { padding: 0 9px; }
    .pages { padding: 12px 7px 35px; }
  }
  @media(max-width: 560px) {
    .shell { grid-template-columns: 1fr; grid-template-rows: 145px minmax(0,1fr); }
    .toc { display: flex; overflow: auto; }
    .toc-item { min-width: 145px; }
    .toc-item.level-2, .toc-item.level-3 { padding-left: 9px; }
    .side-head { padding: 10px 13px; }
  }
`;

class PaperPdfReader extends HTMLElement {
  constructor() {
    super();
    this.attachShadow({ mode: "open" });
    this.pdf = null;
    this.fileName = "";
    this.pageElements = [];
    this.pageTexts = [];
    this.pageSpans = [];
    this.selectionOffsets = null;
    this.currentPage = 1;
    this.selectedText = "";
    this.selectionRange = null;
    this._statusTimer = null;
    this._onSelection = this._onSelection.bind(this);
  }

  connectedCallback() {
    if (this._mounted) return;
    this._mounted = true;

    this.shadowRoot.innerHTML = `
      <style>${styles}</style>
      <div class="shell">
        <aside class="panel sidebar">
          <div class="side-head">
            <div class="eyebrow">DOCUMENT</div>
            <div class="side-title">Contents / 目录</div>
          </div>
          <nav class="toc">
            <div class="empty-toc">Upload a PDF to generate its contents.</div>
          </nav>
        </aside>

        <section class="panel reader">
          <div class="toolbar">
            <div class="filename">No document open</div>
            <div class="controls">
              <button class="control prev" disabled>Previous</button>
              <span class="page-info">— / —</span>
              <button class="control next" disabled>Next</button>
              <button class="upload">Upload PDF</button>
              <input class="file-input" type="file" accept="application/pdf,.pdf" hidden>
            </div>
          </div>

          <div class="pages">
            <div class="welcome">
              <div class="welcome-icon">↥</div>
              <h2>Start reading your paper</h2>
              <p>Upload a PDF. The reader will load its bookmarks or attempt to detect section headings from selectable text.</p>
              <button class="upload">Choose PDF</button>
              <div class="small">Scanned/image-only PDFs are not supported in this module version.</div>
            </div>
          </div>

          <div class="selection-menu">
            <button class="translate">文 A&nbsp; Translate</button>
            <button class="context">✧&nbsp; Context</button>
          </div>
          <div class="status"></div>
        </section>
      </div>
    `;

    this.$ = (selector) => this.shadowRoot.querySelector(selector);

    // Both upload buttons open the same hidden file input.
    this.shadowRoot.querySelectorAll(".upload").forEach((button) => {
      button.addEventListener("click", () => this.$(".file-input").click());
    });

    this.$(".file-input").addEventListener("change", (event) => {
      const file = event.target.files?.[0];
      if (file) this.loadFile(file);
      event.target.value = "";
    });

    this.$(".prev").addEventListener("click", () => {
      this.goToPage(Math.max(1, this.currentPage - 1));
    });

    this.$(".next").addEventListener("click", () => {
      this.goToPage(Math.min(this.pdf?.numPages || 1, this.currentPage + 1));
    });

    this.$(".translate").addEventListener("click", () => this._emitAction("translate"));
    this.$(".context").addEventListener("click", () => this._emitAction("context"));

    // Listen inside the component so selection in the PDF text layer is detected.
    this.$(".pages").addEventListener("mouseup", () => {
      requestAnimationFrame(this._onSelection);
    });
    this.$(".pages").addEventListener("keyup", () => {
      requestAnimationFrame(this._onSelection);
    });

    // Also re-check after the browser updates its Selection object.
    this.shadowRoot.addEventListener("selectionchange", () => {
      requestAnimationFrame(this._onSelection);
    });

    this.shadowRoot.addEventListener("mousedown", (event) => {
      if (!event.composedPath().includes(this.$(".selection-menu"))) {
        this._hideMenu();
      }
    });

    this.$(".pages").addEventListener("scroll", () => this._syncPageFromScroll());

    if (window.ResizeObserver) {
      this._resizeObserver = new ResizeObserver(() => this._fitPages());
      this._resizeObserver.observe(this.$(".pages"));
    }
  }

  async loadFile(file) {
    if (!file || !file.name.toLowerCase().endsWith(".pdf")) {
      return this._showStatus("Please choose a PDF file.");
    }

    if (!window.pdfjsLib) {
      return this._showStatus("PDF.js is unavailable. Check the PDF.js script dependency.");
    }

    this._hideMenu();
    this.fileName = file.name;
    this.$(".filename").textContent = file.name;
    this.$(".pages").innerHTML = `<div class="welcome"><h2>Loading PDF…</h2></div>`;
    this.$(".toc").innerHTML = `<div class="empty-toc">Detecting contents…</div>`;

    try {
      this.pdf = await window.pdfjsLib.getDocument({ data: await file.arrayBuffer() }).promise;
      this.pageElements = [];
      this.pageTexts = [];
      this.pageSpans = [];
      this.currentPage = 1;

      const pages = this.$(".pages");
      pages.innerHTML = "";

      for (let pageNumber = 1; pageNumber <= this.pdf.numPages; pageNumber++) {
        const page = await this.pdf.getPage(pageNumber);
        const viewport = page.getViewport({ scale: 1.35 });

        const slot = document.createElement("div");
        slot.className = "page-slot";
        slot.style.width = `${viewport.width}px`;
        slot.style.height = `${viewport.height}px`;

        const wrapper = document.createElement("div");
        wrapper.className = "page";
        wrapper.id = `paper-page-${pageNumber}`;
        wrapper.style.width = `${viewport.width}px`;
        wrapper.style.height = `${viewport.height}px`;
        wrapper.dataset.width = String(viewport.width);
        wrapper.dataset.height = String(viewport.height);

        const canvas = document.createElement("canvas");
        canvas.width = Math.ceil(viewport.width);
        canvas.height = Math.ceil(viewport.height);
        wrapper.append(canvas);

        const textLayer = document.createElement("div");
        textLayer.className = "textLayer";
        textLayer.style.width = `${viewport.width}px`;
        textLayer.style.height = `${viewport.height}px`;
        // PDF.js 3.11 positions every span with calc(var(--scale-factor) * …).
        // Without this the text layer collapses and selection is unusable.
        textLayer.style.setProperty("--scale-factor", String(viewport.scale));
        wrapper.append(textLayer);

        const pageLabel = document.createElement("span");
        pageLabel.className = "page-no";
        pageLabel.textContent = String(pageNumber);
        wrapper.append(pageLabel);

        pages.append(slot);
        slot.append(wrapper);
        this.pageElements.push(wrapper);

        await page.render({
          canvasContext: canvas.getContext("2d"),
          viewport
        }).promise;

        const textContent = await page.getTextContent();

        if (window.pdfjsLib.renderTextLayer) {
          const textTask = window.pdfjsLib.renderTextLayer({
            textContent,
            container: textLayer,
            viewport,
            textDivs: []
          });
          await textTask.promise;
        }

        // Single source of truth: the page text is assembled from the exact spans
        // the user can select, so offsets always satisfy block.text[start:end]
        // === selected_text on the backend.
        let pageText = "";
        const offsets = [];
        for (const span of textLayer.querySelectorAll("span")) {
          const chunk = span.textContent || "";
          if (!chunk) continue;
          offsets.push({
            element: span,
            start: pageText.length,
            end: pageText.length + chunk.length
          });
          pageText += `${chunk} `;
        }
        this.pageTexts.push(pageText.replace(/ $/, ""));
        this.pageSpans.push(offsets);
      }

      this._fitPages();
      this.$(".page-info").textContent = `1 / ${this.pdf.numPages}`;
      this.$(".prev").disabled = true;
      this.$(".next").disabled = this.pdf.numPages <= 1;

      await this.buildContents();
      pages.scrollTop = 0;
      this._showStatus("PDF loaded.");

      this.dispatchEvent(new CustomEvent("paper-pdf-loaded", {
        bubbles: true,
        composed: true,
        detail: { fileName: file.name, pageCount: this.pdf.numPages }
      }));
    } catch (error) {
      console.error("PDF loading error:", error);
      this.$(".pages").innerHTML = `
        <div class="welcome">
          <h2>Could not open this PDF</h2>
          <p>The file may be damaged or unsupported.</p>
        </div>`;
      this.$(".toc").innerHTML = `<div class="empty-toc">Contents unavailable.</div>`;
      this._showStatus("PDF loading failed.");
    }
  }

  async buildContents() {
    let entries = [];

    try {
      const outline = await this.pdf.getOutline();
      if (outline?.length) entries = await this._flattenOutline(outline);
    } catch (error) {
      console.warn("Could not read PDF outline:", error);
    }

    if (!entries.length) entries = await this._detectHeadings();

    if (!entries.length) {
      entries = [{
        title: "No detectable contents",
        page: 1,
        level: 1,
        disabled: true
      }];
    }

    const nav = this.$(".toc");
    nav.innerHTML = "";

    for (const entry of entries) {
      const button = document.createElement("button");
      button.className = `toc-item level-${Math.min(entry.level || 1, 3)}`;
      button.innerHTML = `<span class="toc-label"></span><span class="toc-page"></span>`;
      button.querySelector(".toc-label").textContent = entry.title;
      button.querySelector(".toc-page").textContent = entry.page ? entry.page : "";

      if (entry.disabled) {
        button.disabled = true;
      } else {
        button.addEventListener("click", () => {
          this.goToPage(entry.page);
          nav.querySelectorAll(".toc-item").forEach((item) => {
            item.classList.remove("active");
          });
          button.classList.add("active");
        });
      }

      nav.append(button);
    }
  }

  async _flattenOutline(nodes, level = 1, result = []) {
    for (const node of nodes) {
      let page = 1;

      try {
        if (node.dest) {
          const destination = typeof node.dest === "string"
            ? await this.pdf.getDestination(node.dest)
            : node.dest;

          if (destination?.[0]) {
            page = (await this.pdf.getPageIndex(destination[0])) + 1;
          }
        }
      } catch (_) {
        // Keep fallback page number.
      }

      result.push({
        title: node.title || "Untitled section",
        page,
        level
      });

      if (node.items?.length) {
        await this._flattenOutline(node.items, level + 1, result);
      }
    }

    return result;
  }

  async _detectHeadings() {
    const headings = [];
    const patterns = [
      /^(abstract|摘要|introduction|引言|materials and methods|methods|方法|results|结果|discussion|讨论|conclusion|结论|references|参考文献|acknowledgements|致谢)$/i,
      /^\d+(?:\.\d+){0,3}[.)]?\s+.{2,100}$/,
      /^(chapter\s+\d+|第[一二三四五六七八九十\d]+章).{0,80}$/i
    ];

    for (let pageNumber = 1; pageNumber <= this.pdf.numPages; pageNumber++) {
      const page = await this.pdf.getPage(pageNumber);
      const content = await page.getTextContent();

      let line = "";
      let lastY = null;
      const lines = [];

      for (const item of content.items) {
        if (!item.str?.trim()) continue;

        const y = Math.round(item.transform[5]);

        if (lastY !== null && Math.abs(y - lastY) > 4) {
          if (line.trim()) lines.push(line.trim());
          line = "";
        }

        line += `${line ? " " : ""}${item.str.trim()}`;
        lastY = y;
      }

      if (line.trim()) lines.push(line.trim());

      for (const raw of lines) {
        const title = raw.replace(/\s+/g, " ").trim();

        if (
          title.length < 3 ||
          title.length > 110 ||
          !patterns.some((pattern) => pattern.test(title))
        ) {
          continue;
        }

        if (headings.some((item) => item.title === title)) continue;

        const numbering = /^(\d+(?:\.\d+)*)/.exec(title);
        headings.push({
          title,
          page: pageNumber,
          level: numbering ? Math.min(numbering[1].split(".").length, 3) : 1
        });
      }
    }

    return headings;
  }

  goToPage(pageNumber) {
    if (!this.pdf) return;

    const page = Math.max(1, Math.min(this.pdf.numPages, pageNumber));
    this.currentPage = page;
    this.pageElements[page - 1]?.scrollIntoView({
      behavior: "smooth",
      block: "start"
    });
    this._updateControls();
    this._hideMenu();
  }

  _syncPageFromScroll() {
    if (!this.pageElements.length) return;

    const container = this.$(".pages");
    const marker = container.getBoundingClientRect().top + container.clientHeight * 0.25;
    let page = 1;

    this.pageElements.forEach((element, index) => {
      if (element.getBoundingClientRect().top <= marker) page = index + 1;
    });

    this.currentPage = page;
    this._updateControls();
  }

  _updateControls() {
    if (!this.pdf) return;

    this.$(".page-info").textContent = `${this.currentPage} / ${this.pdf.numPages}`;
    this.$(".prev").disabled = this.currentPage <= 1;
    this.$(".next").disabled = this.currentPage >= this.pdf.numPages;
  }

  _onSelection() {
    // Chromium exposes the active selection through window.getSelection().
    // Keep the optional ShadowRoot method as a fallback for implementations that support it.
    const selection = this.shadowRoot.getSelection?.() || window.getSelection();

    if (!selection || selection.isCollapsed || !selection.rangeCount) {
      return this._hideMenu();
    }

    const text = selection.toString().trim();
    if (!text) return this._hideMenu();

    const range = selection.getRangeAt(0);
    const anchor = range.commonAncestorContainer;
    const anchorElement = anchor.nodeType === Node.ELEMENT_NODE
      ? anchor
      : anchor.parentElement;

    if (!anchorElement || !this.$(".pages").contains(anchorElement)) {
      return this._hideMenu();
    }

    // Only show the action menu for text selected from the PDF text layer.
    if (!anchorElement.closest(".textLayer")) {
      return this._hideMenu();
    }

    // Map the DOM selection back to exact character offsets in page text.
    const location = this._locateSelection(selection);
    if (!location) {
      this.selectionOffsets = null;
      return this._hideMenu();
    }

    this.selectionOffsets = location;
    this.selectedText = location.selectedText;
    this.selectionRange = range.cloneRange();

    const rect = this.selectionRange.getBoundingClientRect();
    const readerRect = this.$(".reader").getBoundingClientRect();
    const menu = this.$(".selection-menu");

    if (!rect || (!rect.width && !rect.height)) {
      return this._hideMenu();
    }

    const menuWidth = menu.offsetWidth || 190;
    const halfMenu = menuWidth / 2;
    const x = Math.max(
      halfMenu + 8,
      Math.min(readerRect.width - halfMenu - 8, rect.left - readerRect.left + rect.width / 2)
    );
    const y = Math.max(70, rect.top - readerRect.top);

    menu.style.left = `${x}px`;
    menu.style.top = `${y}px`;
    menu.style.display = "flex";
  }

  _emitAction(action) {
    const location = this.selectionOffsets;
    if (!location) {
      return this._showStatus("Select text inside one page of the PDF first.");
    }

    const contextText = this._getParagraphContext();
    const detail = {
      action,
      selectedText: location.selectedText,
      contextText,
      pageNumber: location.pageNumber,
      location
    };

    const eventName = action === "translate" ? "paper-translate" : "paper-context";

    this.dispatchEvent(new CustomEvent(eventName, {
      bubbles: true,
      composed: true,
      detail
    }));

    this.dispatchEvent(new CustomEvent("paper-reader-action", {
      bubbles: true,
      composed: true,
      detail
    }));

    this._showStatus(`${action === "translate" ? "Translate" : "Context"} event sent to host app.`);
    this._hideMenu();
  }

  /**
   * Document payload accepted by paper-term-explainer:
   * one block per page, text identical to what the text layer exposes.
   */
  /**
   * Scale pages down to the available width. The text layer is transformed
   * together with the canvas, so selection stays aligned at any size.
   */
  _fitPages() {
    if (!this.pageElements.length) return;
    const container = this.$(".pages");
    if (!container) return;
    const available = Math.max(240, container.clientWidth - 32);
    for (const page of this.pageElements) {
      const width = Number(page.dataset.width) || page.offsetWidth;
      const height = Number(page.dataset.height) || page.offsetHeight;
      if (!width || !height) continue;
      const scale = Math.min(1, available / width);
      page.style.transform = scale >= 1 ? "" : `scale(${scale})`;
      const slot = page.parentElement;
      if (slot) {
        slot.style.width = `${width * scale}px`;
        slot.style.height = `${height * scale}px`;
      }
    }
  }

  getPaperDocument() {
    const blocks = [];
    this.pageTexts.forEach((text, index) => {
      if (!text.trim()) return;
      blocks.push({
        block_id: `page-${index + 1}`,
        page: index + 1,
        order: blocks.length,
        section: "",
        text
      });
    });
    return {
      document_id: this.fileName || "untitled-pdf",
      blocks
    };
  }

  _pageIndexOf(element) {
    return this.pageElements.findIndex((page) => page.contains(element));
  }

  _spanFor(node) {
    const element = node.nodeType === Node.ELEMENT_NODE ? node : node.parentElement;
    return element?.closest(".textLayer span") || null;
  }

  _offsetInside(span, node, offset) {
    if (node === span) {
      let total = 0;
      for (let i = 0; i < offset && i < span.childNodes.length; i++) {
        total += span.childNodes[i].textContent?.length || 0;
      }
      return total;
    }
    let total = 0;
    for (const child of span.childNodes) {
      if (child === node) return total + Math.min(offset, child.textContent?.length || 0);
      total += child.textContent?.length || 0;
    }
    return null;
  }

  /** Convert the browser selection into page-relative character offsets. */
  _locateSelection(selection) {
    if (!selection || selection.isCollapsed || !selection.rangeCount) return null;

    const range = selection.getRangeAt(0);
    const startSpan = this._spanFor(range.startContainer);
    const endSpan = this._spanFor(range.endContainer);
    if (!startSpan || !endSpan) return null;

    const pageIndex = this._pageIndexOf(startSpan);
    if (pageIndex < 0 || pageIndex !== this._pageIndexOf(endSpan)) return null;

    const offsets = this.pageSpans[pageIndex] || [];
    const startInfo = offsets.find((item) => item.element === startSpan);
    const endInfo = offsets.find((item) => item.element === endSpan);
    if (!startInfo || !endInfo) return null;

    const startWithin = this._offsetInside(startSpan, range.startContainer, range.startOffset);
    const endWithin = this._offsetInside(endSpan, range.endContainer, range.endOffset);
    if (startWithin === null || endWithin === null) return null;

    const start = startInfo.start + startWithin;
    const end = endInfo.start + endWithin;
    if (end <= start) return null;

    return {
      documentId: this.fileName || "untitled-pdf",
      blockId: `page-${pageIndex + 1}`,
      pageNumber: pageIndex + 1,
      start,
      end,
      selectedText: this.pageTexts[pageIndex].slice(start, end)
    };
  }

  _getParagraphContext() {
    if (!this.selectionRange) return this.selectedText;

    const node = this.selectionRange.startContainer;
    const element = node.nodeType === Node.ELEMENT_NODE ? node : node.parentElement;
    const paragraph = element?.closest("p, li, h1, h2, h3, h4, span, div");
    const text = paragraph?.textContent?.replace(/\s+/g, " ").trim();

    return text && text.length >= this.selectedText.length
      ? text
      : this.selectedText;
  }

  _hideMenu() {
    const menu = this.$?.(".selection-menu");
    if (menu) menu.style.display = "none";
  }

  _showStatus(message) {
    const status = this.$(".status");
    status.textContent = message;
    status.classList.add("show");

    clearTimeout(this._statusTimer);
    this._statusTimer = setTimeout(() => {
      status.classList.remove("show");
    }, 2100);
  }
}

if (!customElements.get("paper-pdf-reader")) {
  customElements.define("paper-pdf-reader", PaperPdfReader);
}
