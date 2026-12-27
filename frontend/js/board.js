const byId = (id) => document.getElementById(id);
let project = null,
  assets = [],
  items = [],
  boardId = null,
  paletteId = null,
  typographyId = null;
let palette = [],
  typography = { style: "", recommendations: "", roles: [] },
  conversation = [];
let zoom = 1;
let panX = 50000,
  panY = 50000,
  selectedItemId = null,
  selectedItemIds = new Set(),
  spacePressed = false,
  panPointer = null,
  movingSelection = null;
let undoStack = [],
  redoStack = [],
  lastState = null,
  lastChangeAt = 0,
  restoring = false;
let autoSaveTimer = null;
let designBoardId = null,
  designScene = null,
  editorMounted = false;
const DEFAULT_COLOR = "#f0865f";
const PALETTE_STARTERS = [
  "#f0865f", "#f4d36a", "#a4c76d", "#5cbd9b", "#56b5c5", "#7295dc",
  "#9a79cf", "#ce79b4", "#e47782", "#e6a14c", "#8b938f", "#f4eee6",
  "#292623", "#7c6f64", "#bca9a0", "#f6b6a3", "#d1df8d", "#9bd9d0",
  "#adc5f4", "#d6b7ef", "#f0bbd8", "#bb927c", "#b0b4ba", "#6f8792",
];
function normalizeHexColor(value, fallback = DEFAULT_COLOR) {
  const match = String(value || "").trim().match(/^#([\da-f]{3}|[\da-f]{6})$/i);
  if (!match) return fallback;
  const hex = match[1].toLowerCase();
  return `#${hex.length === 3 ? [...hex].map((part) => part + part).join("") : hex}`;
}
const color = () => normalizeHexColor(palette.at(-1)?.hex);
function bindPanelToggles() {
  const shell = document.querySelector(".board-shell");
  const leftPanel = document.querySelector(".library-panel");
  const rightPanel = document.querySelector(".assistant-panel");
  const applyPanelLayout = () => {
    const hideLeft = shell.classList.contains("hide-left");
    const hideRight = shell.classList.contains("hide-right");
    leftPanel.style.display = hideLeft ? "none" : "";
    rightPanel.style.display = hideRight ? "none" : "";
    if (window.matchMedia("(max-width: 680px)").matches) {
      shell.style.gridTemplateColumns = "minmax(0, 1fr)";
    } else {
      shell.style.gridTemplateColumns = [
        ...(hideLeft ? [] : ["270px"]),
        "minmax(0, 1fr)",
        ...(hideRight ? [] : ["330px"]),
      ].join(" ");
    }
  };
  byId("toggle-left").addEventListener("click", () => {
    // This arrow exclusively collapses the notes/layers/materials panel.
    const hidden = shell.classList.toggle("hide-left");
    applyPanelLayout();
    byId("toggle-left").textContent = hidden ? "❯" : "❮";
    byId("toggle-left").title = hidden ? "Показать левую панель" : "Скрыть левую панель";
    byId("toggle-left").setAttribute("aria-label", byId("toggle-left").title);
  });
  byId("toggle-right").addEventListener("click", () => {
    const hidden = shell.classList.toggle("hide-right");
    applyPanelLayout();
    byId("toggle-right").textContent = hidden ? "❮" : "❯";
    byId("toggle-right").title = hidden ? "Показать правую панель" : "Скрыть правую панель";
    byId("toggle-right").setAttribute("aria-label", byId("toggle-right").title);
  });
  window.addEventListener("resize", applyPanelLayout);
  applyPanelLayout();
}
async function api(url, options = {}) {
  const response = await fetch(url, options);
  let data;
  try {
    data = await response.json();
  } catch {
    throw new Error(`Сервер вернул неожиданный ответ (${response.status}).`);
  }
  if (!response.ok || !data.success)
    throw new Error(data.error || "Не удалось выполнить действие.");
  return data.data;
}
function status(message) {
  byId("save-status").textContent = message;
}
function selectView(button) {
  document
    .querySelectorAll("[data-left-tab]")
    .forEach((tab) => tab.classList.toggle("active", tab === button));
  document.querySelectorAll(".left-content").forEach((section) => {
    section.hidden = section.id !== `left-${button.dataset.leftTab}`;
  });
}
function drawBoard() {
  const canvas = byId("board-canvas"),
    world = byId("board-world");
  world.replaceChildren();
  const stateNow = JSON.stringify(items);
  if (!restoring && lastState !== null && stateNow !== lastState) {
    if (Date.now() - lastChangeAt > 400) undoStack.push(lastState);
    redoStack = [];
    lastChangeAt = Date.now();
    if (undoStack.length > 100) undoStack.shift();
    scheduleAutoSave();
  }
  lastState = stateNow;
  byId("undo-board").disabled = !undoStack.length;
  byId("redo-board").disabled = !redoStack.length;
  canvas.style.setProperty("--zoom", zoom);
  world.style.transform = `translate(${canvas.clientWidth / 2 - panX * zoom}px,${canvas.clientHeight / 2 - panY * zoom}px) scale(${zoom})`;
  byId("empty-board").hidden = items.some((item) => item.on_canvas !== false);
  items.forEach((item) => {
    if (item.type === "note" && item.on_canvas === false) return;
    if (item.type === "stroke") return;
    const card = document.createElement("article");
    card.className = `board-item${selectedItemIds.has(item.id) ? " selected" : ""}`;
    card.dataset.type = item.type;
    card.dataset.id = item.id;
    card.draggable = true;
    card.style.setProperty("--x", `${item.x ?? 30}px`);
    card.style.setProperty("--y", `${item.y ?? 30}px`);
    card.style.setProperty("--w", `${item.w || 220}px`);
    card.style.setProperty("--h", `${item.h || 130}px`);
    card.style.transform = `rotate(${item.rotation || 0}deg)`;
    card.style.opacity = String(item.opacity ?? 1);
    card.style.borderRadius = `${item.radius ?? 8}px`;
    card.style.borderWidth = `${item.strokeWidth ?? 1}px`;
    card.hidden = item.visible === false;
    if (item.type === "reference") {
      const asset = assets.find((entry) => entry.id === item.asset_id);
      if (!asset) return;
      const image = document.createElement("img");
      image.src = `/api/projects/${project.id}/assets/${asset.id}?inline=1`;
      image.alt = asset.filename;
      card.append(image);
      const title = document.createElement("small");
      title.textContent = asset.filename;
      card.append(title);
    } else if (item.type === "line" || item.type === "arrow") {
      card.classList.add("vector-object");
      const line = document.createElement("div");
      line.className = `vector-line${item.type === "arrow" ? " is-arrow" : ""}`;
      line.style.background = item.fill || "#f0865f";
      card.style.background = "transparent";
      card.style.border = "0";
      card.append(line);
    } else if (item.type === "circle" || item.type === "rectangle") {
      card.style.background = item.fill || "#f0865f";
    } else {
      card.style.background =
        item.fill || (item.type === "text" ? "#262321" : "#f5eee6");
      const input = document.createElement(
        item.type === "text" ? "input" : "textarea",
      );
      input.value = item.text || "";
      input.placeholder = item.type === "text" ? "Текст на доске" : "Заметка…";
      input.addEventListener("input", () => {
        item.text = input.value;
        renderLibrary();
      });
      card.append(input);
    }
    const actions = document.createElement("div");
    actions.className = "item-actions";
    const remove = document.createElement("button");
    remove.type = "button";
    remove.textContent = "Удалить";
    remove.addEventListener("click", () => {
      items = items.filter((entry) => entry.id !== item.id);
      drawBoard();
      renderLibrary();
    });
    actions.append(remove);
    card.append(actions);
    card.addEventListener("pointerdown", (event) => {
      if (event.target.closest("input,textarea,button")) return;
      if (event.shiftKey) {
        if (selectedItemIds.has(item.id)) selectedItemIds.delete(item.id);
        else selectedItemIds.add(item.id);
      } else if (item.group_id)
        selectedItemIds = new Set(
          items
            .filter((entry) => entry.group_id === item.group_id)
            .map((entry) => entry.id),
        );
      else if (!selectedItemIds.has(item.id))
        selectedItemIds = new Set([item.id]);
      selectedItemId = item.id;
      syncInspector(item);
      drawBoard();
    });
    card.addEventListener("dragstart", (event) =>
      event.dataTransfer.setData("text/plain", item.id),
    );
    card.addEventListener("dragstart", () => {
      const ids = selectedItemIds.has(item.id)
        ? [...selectedItemIds]
        : [item.id];
      movingSelection = ids.map((id) => {
        const target = items.find((entry) => entry.id === id);
        return [target, target.x, target.y];
      });
    });
    card.addEventListener("dragend", (event) => {
      const point = worldPoint(event.clientX, event.clientY);
      const dx = point.x - item.x - 30,
        dy = point.y - item.y - 15;
      (movingSelection || [[item, item.x, item.y]]).forEach(
        ([target, x, y]) => {
          if (typeof target.x === "number") target.x = x + dx;
          if (typeof target.y === "number") target.y = y + dy;
        },
      );
      movingSelection = null;
      drawBoard();
    });
    card.addEventListener("pointerup", () => {
      if (
        item.type === "stroke" ||
        item.type === "circle" ||
        item.type === "line" ||
        item.type === "arrow"
      )
        return;
      item.w = Math.round(card.offsetWidth / 8) * 8;
      item.h = Math.round(card.offsetHeight / 8) * 8;
      card.style.width = `${item.w}px`;
      card.style.height = `${item.h}px`;
    });
    world.append(card);
  });
  items
    .filter((item) => item.type === "stroke" && item.on_canvas !== false)
    .forEach((item) => {
      const svg = document.createElementNS("http://www.w3.org/2000/svg", "svg");
      svg.classList.add("board-stroke");
      svg.style.cssText =
        "position:absolute;inset:0;width:100000px;height:100000px;overflow:visible;pointer-events:none";
      const path = document.createElementNS(
        "http://www.w3.org/2000/svg",
        "polyline",
      );
      path.setAttribute(
        "points",
        item.points.map((point) => point.join(",")).join(" "),
      );
      path.setAttribute("fill", "none");
      path.setAttribute("stroke", item.fill);
      path.setAttribute("stroke-width", "5");
      path.setAttribute("stroke-linecap", "round");
      path.setAttribute("stroke-linejoin", "round");
      svg.append(path);
      world.append(svg);
    });
}
function scheduleAutoSave() {
  if (!project) return;
  clearTimeout(autoSaveTimer);
  status("Есть несохранённые изменения…");
  autoSaveTimer = setTimeout(async () => {
    await saveBoard();
  }, 900);
}
function restoreHistory(from, to) {
  if (!from.length) return;
  to.push(JSON.stringify(items));
  items = JSON.parse(from.pop());
  restoring = true;
  drawBoard();
  renderLibrary();
  restoring = false;
}
function syncInspector(item) {
  byId("selected-color").value = /^#[\da-f]{6}$/i.test(item.fill || "")
    ? item.fill
    : "#f0865f";
  byId("selected-width").value = item.w || 220;
  byId("selected-height").value = item.h || 130;
  byId("selected-text").value = item.text || "";
  byId("selected-rotation").value = item.rotation || 0;
  byId("selected-opacity").value = Math.round((item.opacity ?? 1) * 100);
  byId("selected-radius").value = item.radius ?? 8;
  byId("selected-stroke").value = item.strokeWidth ?? 1;
}
function worldPoint(clientX, clientY) {
  const rect = byId("board-canvas").getBoundingClientRect();
  return {
    x: (clientX - rect.left - rect.width / 2) / zoom + panX,
    y: (clientY - rect.top - rect.height / 2) / zoom + panY,
  };
}
function renderLayers() {
  const list = byId("layer-list");
  list.replaceChildren();
  const layers = window.designityBoardEditor?.getLayers?.() || [];
  if (!layers.length) {
    const empty = document.createElement("p");
    empty.className = "layers-empty";
    empty.textContent = "На доске пока нет объектов";
    list.append(empty);
    return;
  }
  const names = {
    rectangle: ["▱", "Прямоугольник"],
    ellipse: ["◯", "Круг"],
    diamond: ["◇", "Ромб"],
    text: ["T", "Текст"],
    image: ["▧", "Изображение"],
    line: ["／", "Линия"],
    arrow: ["➜", "Стрелка"],
    freedraw: ["✎", "Рисунок"],
    frame: ["▣", "Фрейм"],
  };
  layers.forEach((layer, index) => {
    const row = document.createElement("div");
    row.className = `layer-row${layer.selected ? " is-selected" : ""}`;
    row.title = layer.text || names[layer.type]?.[1] || "Объект";
    const icon = document.createElement("span");
    icon.className = "layer-icon";
    icon.textContent = names[layer.type]?.[0] || "◇";
    if (layer.color && /^#[\da-f]{6}$/i.test(layer.color))
      icon.style.setProperty("--layer-color", layer.color);
    const select = document.createElement("button");
    select.className = "layer-name";
    select.type = "button";
    select.textContent = (layer.text || names[layer.type]?.[1] || "Объект").replace(/\s+/g, " ").trim().slice(0, 42);
    select.addEventListener("click", () => {
      window.designityBoardEditor?.selectLayer(layer.id);
      renderLayers();
    });
    const controls = document.createElement("div");
    controls.className = "layer-controls";
    const up = document.createElement("button");
    up.type = "button";
    up.className = "layer-order-button";
    up.textContent = "↑";
    up.title = "Поднять слой";
    up.setAttribute("aria-label", `Поднять слой ${index + 1}`);
    up.disabled = index === 0;
    up.addEventListener("click", () => {
      window.designityBoardEditor?.moveLayer(layer.id, 1);
      renderLayers();
    });
    const down = document.createElement("button");
    down.type = "button";
    down.className = "layer-order-button";
    down.textContent = "↓";
    down.title = "Опустить слой";
    down.setAttribute("aria-label", `Опустить слой ${index + 1}`);
    down.disabled = index === layers.length - 1;
    down.addEventListener("click", () => {
      window.designityBoardEditor?.moveLayer(layer.id, -1);
      renderLayers();
    });
    controls.append(up, down);
    row.append(icon, select, controls);
    list.append(row);
  });
}

function renderLibrary() {
  const list = byId("note-list");
  list.replaceChildren();
  items
    .filter((item) => item.type === "note" || item.type === "text")
    .forEach((item) => {
      const wrapper = document.createElement("div");
      wrapper.className = "note-edit";
      wrapper.draggable = item.type === "note" && item.on_canvas === false;
      wrapper.addEventListener("dragstart", (event) =>
        event.dataTransfer.setData("text/plain", item.id),
      );
      const input = document.createElement("textarea");
      input.value = item.text || "";
      input.placeholder = "Заметка проекта";
      input.addEventListener("input", () => {
        item.text = input.value;
        const boardInput = document.querySelector(
          `[data-id="${CSS.escape(item.id)}"] textarea,[data-id="${CSS.escape(item.id)}"] input`,
        );
        if (boardInput && boardInput !== document.activeElement)
          boardInput.value = item.text;
      });
      const focus = document.createElement("button");
      focus.className = "library-note";
      focus.textContent =
        item.on_canvas === false
          ? "Перетащить заметку на доску ↗"
          : "Показать на доске ↗";
      focus.addEventListener("click", () =>
        document
          .querySelector(`[data-id="${CSS.escape(item.id)}"]`)
          ?.scrollIntoView({ block: "center", inline: "center" }),
      );
      wrapper.append(input, focus);
      list.append(wrapper);
    });
  renderLayers();
  const assetList = byId("asset-list");
  assetList.replaceChildren();
  assets.forEach((asset) => {
    const row = document.createElement("div");
    row.className = "library-asset";
    row.draggable = true;
    row.title = "Перетащи фото на холст или нажми, чтобы добавить в центр";
    const image = document.createElement("img");
    image.src = `/api/projects/${project.id}/assets/${asset.id}?inline=1`;
    image.alt = "";
    const name = document.createElement("span");
    name.textContent = asset.filename;
    row.append(image, name);
    row.addEventListener("dragstart", (event) =>
      event.dataTransfer.setData("application/x-designity-asset", asset.id),
    );
    row.addEventListener("click", async () => {
      try {
        await window.designityBoardEditor?.addImage(image.src);
        status("Фото добавлено на доску");
      } catch (error) {
        status(error.message);
      }
    });
    assetList.append(row);
  });
  const colors = byId("color-list");
  colors.replaceChildren();
  palette.forEach((entry) => {
    entry.hex = normalizeHexColor(entry.hex);
    const row = document.createElement("div");
    row.className = "palette-entry";
    const applyButton = document.createElement("button");
    applyButton.type = "button";
    applyButton.className = "palette-apply";
    const swatch = document.createElement("i");
    swatch.style.backgroundColor = entry.hex;
    const name = document.createElement("span");
    const colorName = entry.name || "Цвет";
    name.textContent = `${colorName} · ${entry.hex}`;
    const picker = document.createElement("input");
    picker.type = "color";
    picker.value = entry.hex;
    picker.setAttribute("aria-label", `Изменить цвет «${colorName}»`);
    picker.addEventListener("click", (event) => event.stopPropagation());
    picker.addEventListener("input", () => {
      entry.hex = normalizeHexColor(picker.value);
      swatch.style.backgroundColor = entry.hex;
      name.textContent = `${colorName} · ${entry.hex}`;
    });
    applyButton.append(swatch, name);
    applyButton.title = "Применить к выделенным объектам или использовать для новых";
    const applyColor = () => window.designityBoardEditor?.setColor(entry.hex);
    applyButton.addEventListener("click", applyColor);
    row.append(applyButton, picker);
    colors.append(row);
  });
  const typeList = byId("type-list");
  typeList.replaceChildren();
  if (!Array.isArray(typography.roles)) typography.roles = [];
  ["heading", "body", "accent"].forEach((role) => {
    let saved = typography.roles.find((entry) => entry.role === role);
    if (!saved) {
      saved = {
        role,
        family: "system-ui, sans-serif",
        size: role === "heading" ? 40 : 16,
      };
      typography.roles.push(saved);
    }
    saved.size = Math.max(10, Math.min(72, Number(saved.size) || 16));
    const roleName = role === "heading" ? "Заголовок" : role === "body" ? "Основной" : "Акцент";
    const label = document.createElement("label");
    label.className = "type-entry";
    const description = document.createElement("span");
    description.textContent = `${roleName} · ${saved.size}px`;
    const size = document.createElement("input");
    size.type = "range";
    size.min = 10;
    size.max = 72;
    size.value = saved.size;
    size.addEventListener("input", () => {
      saved.size = Number(size.value);
      description.textContent = `${roleName} · ${saved.size}px`;
    });
    label.append(description, size);
    typeList.append(label);
  });
}
async function saveBoard() {
  if (!project || !designScene) return;
  try {
    designScene = window.designityBoardEditor?.getData() || designScene;
    const data = await api(
      designBoardId
        ? `/api/projects/${project.id}/artifacts/${designBoardId}`
        : `/api/projects/${project.id}/artifacts`,
      {
        method: designBoardId ? "PUT" : "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ kind: "design_board", payload: designScene }),
      },
    );
    designBoardId = data.id;
    status("Доска сохранена в DESIGNITY");
  } catch (error) {
    status(error.message);
  }
}
function addItem(type) {
  if (!project) return status("Сначала выбери проект.");
  if (project.mode !== "pro")
    return status("Инструменты доски доступны в Pro-проекте.");
  if (type === "brush") {
    activeTool = "brush";
    status("Кисть выбрана: рисуй на поле доски.");
    return;
  }
  const point = { x: panX, y: panY };
  items.push({
    id: crypto.randomUUID(),
    type,
    text: type === "note" ? "Новая заметка" : type === "text" ? "Текст" : "",
    on_canvas: type === "note" ? false : true,
    fill: color(),
    x: point.x + (items.length % 6) * 28,
    y: point.y + (items.length % 7) * 24,
    w: type === "circle" ? 150 : 220,
    h: type === "circle" ? 150 : 130,
  });
  drawBoard();
  renderLibrary();
}
let activeTool = null,
  activeStroke = null;
async function openProject(id) {
  if (!id) {
    project = null;
    designBoardId = null;
    designScene = {
      elements: [],
      appState: { viewBackgroundColor: "#171615", theme: "dark" },
      files: {},
    };
    window.designityBoardEditor?.load(designScene);
    items = [];
    drawBoard();
    return;
  }
  try {
    const data = await api(`/api/projects/${id}`);
    project = data.project;
    assets = data.assets;
    const board = data.artifacts.find((entry) => entry.kind === "moodboard");
    boardId = board?.id || null;
    const designBoard = data.artifacts.find(
      (entry) => entry.kind === "design_board",
    );
    designBoardId = designBoard?.id || null;
    designScene = designBoard?.payload || {
      elements: [],
      appState: { viewBackgroundColor: "#171615", theme: "dark" },
      files: {},
    };
    window.designityBoardEditor?.load(designScene);
    undoStack = [];
    redoStack = [];
    lastState = null;
    items =
      board?.payload?.items ||
      assets
        .filter((asset) => asset.kind === "reference")
        .map((asset, index) => ({
          id: crypto.randomUUID(),
          type: "reference",
          asset_id: asset.id,
          x: 50000 + index * 260,
          y: 50000 + index * 220,
        }));
    items.forEach((item, index) => {
      if (typeof item.x !== "number") item.x = 50000 + index * 260;
      else if (item.x < 2000) item.x += 50000;
      if (typeof item.y !== "number") item.y = 50000 + index * 220;
      else if (item.y < 2000) item.y += 50000;
    });
    const colorArtifact = data.artifacts.find(
      (entry) => entry.kind === "palette",
    );
    paletteId = colorArtifact?.id || null;
    palette = colorArtifact?.payload?.colors || [];
    const typeArtifact = data.artifacts.find(
      (entry) => entry.kind === "typography",
    );
    typographyId = typeArtifact?.id || null;
    typography = typeArtifact?.payload || typography;
    const chat = data.artifacts.find((entry) => entry.kind === "conversation");
    conversation = chat?.payload?.messages || [];
    byId("board-title").textContent = project.name;
    status(
      designBoardId
        ? "Доска проекта загружена"
        : "Новая доска · добавь объект, чтобы начать",
    );
    drawBoard();
    renderLibrary();
    renderChat();
  } catch (error) {
    status(error.message);
  }
}
function renderChat() {
  const log = byId("chat-messages");
  log.replaceChildren();
  conversation.forEach((message) => {
    const bubble = document.createElement("article");
    bubble.className = `chat-message ${message.role === "user" ? "user" : ""}`;
    const p = document.createElement("div");
    p.textContent = message.content || "";
    bubble.append(p);
    if (message.image_asset_id) {
      const image = document.createElement("img");
      image.src = `/api/projects/${project.id}/assets/${message.image_asset_id}?inline=1`;
      bubble.append(image);
    }
    const boardActions = Array.isArray(message.board_actions)
      ? message.board_actions.slice(0, 8)
      : [];
    if (boardActions.length) {
      const proposal = document.createElement("div");
      proposal.className = "board-proposal";
      const description = document.createElement("span");
      const labels = {
        note: "заметка",
        text: "текст",
        circle: "круг",
        rectangle: "фигура",
        line: "линия",
        arrow: "стрелка",
      };
      description.textContent = `На холсте: ${boardActions
        .map((action) => `${labels[action.type] || "объект"}${action.text ? ` «${action.text.slice(0, 45)}»` : ""}`)
        .join(", ")}`;
      const apply = document.createElement("button");
      apply.type = "button";
      apply.textContent = "Нарисовать на доске";
      apply.addEventListener("click", async () => {
        const editor = window.designityBoardEditor;
        if (!editor) {
          status("Редактор доски ещё загружается.");
          return;
        }
        editor.addAIObjects(boardActions);
        designScene = editor.getData();
        await saveBoard();
        apply.disabled = true;
        apply.textContent = "Нарисовано";
      });
      proposal.append(description, apply);
      bubble.append(proposal);
    }
    log.append(bubble);
  });
  log.scrollTop = log.scrollHeight;
}
async function submitChat(event) {
  event.preventDefault();
  if (!project) {
    byId("chat-status").textContent = "Сначала выбери проект в списке сверху.";
    return;
  }
  const message = byId("chat-input").value.trim();
  if (!message) return;
  const form = new FormData();
  form.append("message", message);
  form.append("language", "ru");
  if (byId("chat-image").files[0])
    form.append("image", byId("chat-image").files[0]);
  byId("chat-send").disabled = true;
  byId("chat-status").textContent = "ИИ работает с контекстом проекта…";
  try {
    const data = await api(`/api/projects/${project.id}/continue`, {
      method: "POST",
      body: form,
    });
    conversation = data.messages || [];
    renderChat();
    byId("chat-input").value = "";
    byId("chat-image").value = "";
    byId("chat-status").textContent = "Ответ сохранён в истории проекта.";
  } catch (error) {
    byId("chat-status").textContent = error.message;
  } finally {
    byId("chat-send").disabled = false;
  }
}
async function savePalette() {
  if (!project || project.mode !== "pro")
    return status("Палитра доступна в Pro-проекте.");
  try {
    const data = await api(
      paletteId
        ? `/api/projects/${project.id}/artifacts/${paletteId}`
        : `/api/projects/${project.id}/artifacts`,
      {
        method: paletteId ? "PUT" : "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ kind: "palette", payload: { colors: palette } }),
      },
    );
    paletteId = data.id;
    status("Палитра сохранена");
    renderLibrary();
  } catch (error) {
    status(error.message);
  }
}
async function saveTypography() {
  if (!project || project.mode !== "pro")
    return status("Типографика доступна в Pro-проекте.");
  try {
    const data = await api(
      typographyId
        ? `/api/projects/${project.id}/artifacts/${typographyId}`
        : `/api/projects/${project.id}/artifacts`,
      {
        method: typographyId ? "PUT" : "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ kind: "typography", payload: typography }),
      },
    );
    typographyId = data.id;
    status("Типографика сохранена");
    renderLibrary();
  } catch (error) {
    status(error.message);
  }
}
(async function init() {
  bindPanelToggles();
  byId("chat-form").addEventListener("submit", submitChat);
  if (!window.designityMountEditor)
    await new Promise((resolve) =>
      window.addEventListener("designity-excalidraw-ready", resolve, {
        once: true,
      }),
    );
  window.designityMountEditor((scene) => {
    designScene = scene;
    scheduleAutoSave();
    renderLayers();
  });
  editorMounted = true;
  document
    .querySelectorAll("[data-left-tab]")
    .forEach((button) =>
      button.addEventListener("click", () => selectView(button)),
    );
  const projects = await api("/api/projects");
  projects.forEach((item) => {
    const option = document.createElement("option");
    option.value = item.id;
    option.textContent = `${item.name} · ${item.mode.toUpperCase()}`;
    byId("project-select").append(option);
  });
  byId("project-select").addEventListener("change", (event) =>
    openProject(event.target.value),
  );
  const setZoom = (value) => {
    zoom = Math.max(0.25, Math.min(2.5, value));
    byId("zoom-value").textContent = `${Math.round(zoom * 100)}%`;
    drawBoard();
  };
  byId("zoom-out").addEventListener("click", () => setZoom(zoom - 0.1));
  byId("zoom-in").addEventListener("click", () => setZoom(zoom + 0.1));
  byId("fit-board").addEventListener("click", () => {
    const visible = items.filter(
      (item) => item.on_canvas !== false && item.type !== "stroke",
    );
    if (!visible.length) {
      panX = 50000;
      panY = 50000;
      zoom = 1;
    } else {
      const minX = Math.min(...visible.map((item) => item.x || 0)),
        minY = Math.min(...visible.map((item) => item.y || 0));
      const maxX = Math.max(
          ...visible.map((item) => (item.x || 0) + (item.w || 220)),
        ),
        maxY = Math.max(
          ...visible.map((item) => (item.y || 0) + (item.h || 130)),
        );
      const canvas = byId("board-canvas");
      zoom = Math.max(
        0.25,
        Math.min(
          1.5,
          Math.min(
            (canvas.clientWidth - 80) / Math.max(100, maxX - minX),
            (canvas.clientHeight - 80) / Math.max(100, maxY - minY),
          ),
        ),
      );
      panX = (minX + maxX) / 2;
      panY = (minY + maxY) / 2;
    }
    byId("zoom-value").textContent = `${Math.round(zoom * 100)}%`;
    drawBoard();
  });
  byId("board-canvas").addEventListener("pointerdown", (event) => {
    if (event.target.closest("#designity-editor-root")) return;
    if (event.button === 1 || (spacePressed && event.button === 0)) {
      panPointer = { id: event.pointerId, x: event.clientX, y: event.clientY };
      byId("board-canvas").setPointerCapture(event.pointerId);
      byId("board-canvas").classList.add("panning");
      event.preventDefault();
      return;
    }
    if (
      activeTool !== "brush" ||
      !project ||
      event.target.closest(".board-item")
    )
      return;
    const point = worldPoint(event.clientX, event.clientY);
    activeStroke = {
      id: crypto.randomUUID(),
      type: "stroke",
      points: [[point.x, point.y]],
      fill: color(),
    };
    items.push(activeStroke);
    byId("board-canvas").setPointerCapture(event.pointerId);
  });
  byId("board-canvas").addEventListener("dragover", (event) =>
    event.preventDefault(),
  );
  byId("board-canvas").addEventListener(
    "drop",
    async (event) => {
      const assetId = event.dataTransfer.getData(
        "application/x-designity-asset",
      );
      if (assetId && project) {
        event.preventDefault();
        event.stopPropagation();
        const point = window.designityBoardEditor?.scenePoint(
          event.clientX,
          event.clientY,
        );
        try {
          await window.designityBoardEditor?.addImage(
            `/api/projects/${project.id}/assets/${assetId}?inline=1`,
            point,
          );
          status("Фото добавлено в указанное место");
        } catch (error) {
          status(error.message);
        }
        return;
      }
      if (event.target.closest("#designity-editor-root")) return;
      event.preventDefault();
      const item = items.find(
        (entry) => entry.id === event.dataTransfer.getData("text/plain"),
      );
      if (!item || item.type !== "note") return;
      const point = worldPoint(event.clientX, event.clientY);
      item.on_canvas = true;
      item.x = point.x;
      item.y = point.y;
      drawBoard();
      renderLibrary();
    },
    true,
  );
  byId("board-canvas").addEventListener("pointermove", (event) => {
    if (panPointer?.id === event.pointerId) {
      panX -= (event.clientX - panPointer.x) / zoom;
      panY -= (event.clientY - panPointer.y) / zoom;
      panPointer.x = event.clientX;
      panPointer.y = event.clientY;
      drawBoard();
      return;
    }
    if (!activeStroke || activeStroke.points.length >= 500) return;
    const point = worldPoint(event.clientX, event.clientY);
    activeStroke.points.push([point.x, point.y]);
    drawBoard();
  });
  ["pointerup", "pointercancel"].forEach((name) =>
    byId("board-canvas").addEventListener(name, () => {
      if (panPointer) {
        panPointer = null;
        byId("board-canvas").classList.remove("panning");
      }
      if (activeStroke) {
        if (activeStroke.points.length < 2)
          items = items.filter((item) => item !== activeStroke);
        activeStroke = null;
        drawBoard();
      }
    }),
  );
  window.addEventListener("keydown", (event) => {
    if (event.target.closest?.("#designity-editor-root")) return;
    if (
      event.code === "Space" &&
      !event.target.matches("input,textarea,select")
    ) {
      spacePressed = true;
      byId("board-canvas").classList.add("space-pan");
      event.preventDefault();
    }
  });
  window.addEventListener("keyup", (event) => {
    if (event.code === "Space") {
      spacePressed = false;
      byId("board-canvas").classList.remove("space-pan");
    }
  });
  byId("board-canvas").addEventListener(
    "wheel",
    (event) => {
      if (event.target.closest("#designity-editor-root")) return;
      event.preventDefault();
      const point = worldPoint(event.clientX, event.clientY);
      zoom = Math.max(
        0.25,
        Math.min(2.5, zoom * (event.deltaY < 0 ? 1.08 : 0.92)),
      );
      const rect = byId("board-canvas").getBoundingClientRect();
      panX = point.x - (event.clientX - rect.left - rect.width / 2) / zoom;
      panY = point.y - (event.clientY - rect.top - rect.height / 2) / zoom;
      byId("zoom-value").textContent = `${Math.round(zoom * 100)}%`;
      drawBoard();
    },
    { passive: false },
  );
  byId("selected-color").addEventListener("input", (event) => {
    const item = items.find((entry) => entry.id === selectedItemId);
    if (item) {
      item.fill = event.target.value;
      drawBoard();
    }
  });
  byId("selected-width").addEventListener("change", (event) => {
    const item = items.find((entry) => entry.id === selectedItemId);
    if (item) {
      item.w = Math.max(40, Math.min(2000, Number(event.target.value) || 220));
      drawBoard();
    }
  });
  byId("selected-height").addEventListener("change", (event) => {
    const item = items.find((entry) => entry.id === selectedItemId);
    if (item) {
      item.h = Math.max(40, Math.min(2000, Number(event.target.value) || 130));
      drawBoard();
    }
  });
  [
    ["selected-rotation", "rotation", Number],
    ["selected-opacity", "opacity", (value) => Number(value) / 100],
    ["selected-radius", "radius", Number],
    ["selected-stroke", "strokeWidth", Number],
  ].forEach(([id, field, convert]) =>
    byId(id).addEventListener("input", (event) => {
      const item = items.find((entry) => entry.id === selectedItemId);
      if (!item) return;
      item[field] = convert(event.target.value);
      drawBoard();
    }),
  );
  byId("selected-text").addEventListener("input", (event) => {
    const item = items.find((entry) => entry.id === selectedItemId);
    if (item) {
      item.text = event.target.value;
      const boardInput = document.querySelector(
        `[data-id="${CSS.escape(item.id)}"] textarea,[data-id="${CSS.escape(item.id)}"] input`,
      );
      if (boardInput) boardInput.value = item.text;
      renderLibrary();
    }
  });
  byId("delete-selected").addEventListener("click", () => {
    items = items.filter(
      (item) => !selectedItemIds.has(item.id) && item.id !== selectedItemId,
    );
    selectedItemIds.clear();
    selectedItemId = null;
    drawBoard();
    renderLibrary();
  });
  byId("group-selection")?.addEventListener("click", () => {
    if (selectedItemIds.size < 2)
      return status("Выбери минимум два объекта с Shift.");
    const id = crypto.randomUUID();
    items
      .filter((item) => selectedItemIds.has(item.id))
      .forEach((item) => {
        item.group_id = id;
      });
    status("Объекты сгруппированы");
    drawBoard();
    renderLibrary();
  });
  byId("ungroup-selection")?.addEventListener("click", () => {
    items
      .filter((item) => selectedItemIds.has(item.id))
      .forEach((item) => {
        delete item.group_id;
      });
    status("Группа разделена");
    drawBoard();
    renderLibrary();
  });
  byId("align-left")?.addEventListener("click", () => {
    const selected = items.filter((item) => selectedItemIds.has(item.id));
    if (selected.length < 2) return;
    const edge = Math.min(...selected.map((item) => item.x || 0));
    selected.forEach((item) => {
      if (item.type !== "stroke") item.x = edge;
    });
    drawBoard();
  });
  byId("align-top")?.addEventListener("click", () => {
    const selected = items.filter((item) => selectedItemIds.has(item.id));
    if (selected.length < 2) return;
    const edge = Math.min(...selected.map((item) => item.y || 0));
    selected.forEach((item) => {
      if (item.type !== "stroke") item.y = edge;
    });
    drawBoard();
  });
  window.addEventListener("keydown", (event) => {
    if ((event.ctrlKey || event.metaKey) && event.key.toLowerCase() === "z") {
      event.preventDefault();
      restoreHistory(
        event.shiftKey ? redoStack : undoStack,
        event.shiftKey ? undoStack : redoStack,
      );
      return;
    }
    if (event.target.matches("input,textarea,select")) return;
    if (
      (event.key === "Delete" || event.key === "Backspace") &&
      selectedItemIds.size
    ) {
      event.preventDefault();
      items = items.filter((item) => !selectedItemIds.has(item.id));
      selectedItemIds.clear();
      selectedItemId = null;
      drawBoard();
      renderLibrary();
    }
    if (
      (event.ctrlKey || event.metaKey) &&
      event.key.toLowerCase() === "d" &&
      selectedItemIds.size
    ) {
      event.preventDefault();
      const copies = items
        .filter((item) => selectedItemIds.has(item.id))
        .map((item) => ({
          ...item,
          id: crypto.randomUUID(),
          x: (item.x || panX) + 35,
          y: (item.y || panY) + 35,
          group_id: undefined,
        }));
      items.push(...copies);
      selectedItemIds = new Set(copies.map((item) => item.id));
      selectedItemId = copies.at(-1)?.id;
      drawBoard();
      renderLibrary();
    }
    if (!event.ctrlKey && !event.metaKey && !event.altKey) {
      const hotkeys = {
        n: "note",
        t: "text",
        r: "rectangle",
        o: "circle",
        v: null,
      };
      if (Object.hasOwn(hotkeys, event.key.toLowerCase())) {
        if (hotkeys[event.key.toLowerCase()])
          addItem(hotkeys[event.key.toLowerCase()]);
        else activeTool = null;
      }
    }
  });
  byId("board-image-upload").addEventListener("change", async (event) => {
    const file = event.target.files[0];
    if (!project || !file) return;
    if (project.mode !== "pro") {
      status("Фотографии на доску доступны в Pro-проекте.");
      event.target.value = "";
      return;
    }
    const form = new FormData();
    form.append("kind", "reference");
    form.append("files", file);
    try {
      const uploaded = await api(`/api/projects/${project.id}/assets`, {
        method: "POST",
        body: form,
      });
      const asset = uploaded[0];
      assets.push(asset);
      const point = { x: panX, y: panY };
      items.push({
        id: crypto.randomUUID(),
        type: "reference",
        asset_id: asset.id,
        x: point.x,
        y: point.y,
        w: 300,
        h: 230,
        fill: "#f5eee6",
      });
      drawBoard();
      renderLibrary();
      status(
        "Фото добавлено на доску. Сохрани доску, чтобы сохранить размещение.",
      );
    } catch (error) {
      status(error.message);
    } finally {
      event.target.value = "";
    }
  });
  byId("undo-board").addEventListener("click", () =>
    restoreHistory(undoStack, redoStack),
  );
  byId("redo-board").addEventListener("click", () =>
    restoreHistory(redoStack, undoStack),
  );
  byId("save-board").addEventListener("click", saveBoard); byId("export-board").addEventListener("click", () => window.designityBoardEditor?.exportPng((project?.name || "designity-board").replace(/[\\/:*?"<>|]+/g, "-").trim())); byId("export-svg").addEventListener("click", () => window.designityBoardEditor?.exportSvg((project?.name || "designity-board").replace(/[\\/:*?"<>|]+/g, "-").trim()));
  byId("add-note").addEventListener("click", () => {
    if (!project) return status("Сначала выбери проект.");
    if (project.mode !== "pro")
      return status("Заметки на доске доступны в Pro-проекте.");
    window.designityBoardEditor?.addNote("Новая заметка");
    status("Заметка добавлена на доску");
  });
  document
    .querySelectorAll("[data-create]")
    .forEach((button) =>
      button.addEventListener("click", () => addItem(button.dataset.create)),
    );
  byId("add-color").addEventListener("click", () => {
    if (palette.length >= 24) return;
    const usedColors = new Set(palette.map((entry) => normalizeHexColor(entry.hex)));
    const nextColor = PALETTE_STARTERS.find((candidate) => !usedColors.has(candidate)) || DEFAULT_COLOR;
    palette.push({
      name: `Цвет ${palette.length + 1}`,
      hex: nextColor,
      usage: "",
    });
    renderLibrary();
  });
  byId("save-colors").addEventListener("click", savePalette);
  byId("save-type").addEventListener("click", saveTypography);
})().catch((error) => {
  status(error.message);
  byId("chat-status").textContent = `Не удалось запустить доску: ${error.message}`;
});
