const uploadZone = document.querySelector("#upload-zone");
const fileInput = document.querySelector("#reference-input");
const uploadTitle = document.querySelector("#upload-title");
const uploadSubtitle = document.querySelector("#upload-subtitle");
const analyzeButton = document.querySelector("#analyze-button");
const feedback = document.querySelector("#feedback");
const selectedFilesBox = document.querySelector("#selected-files");
const descriptionInput = document.querySelector("#project-description");
const results = document.querySelector("#results");

const MIN_IMAGES = 2;
const MAX_IMAGES = 10;
const MAX_FILE_SIZE = 10 * 1024 * 1024;
const ALLOWED_TYPES = ["image/jpeg", "image/png", "image/webp"];

let selectedImages = [];
let rejectedFiles = [];
let latestAnalysis = null;
let analysisInProgress = false;
const previewUrls = new Set();

function setFeedback(message, isError = true) {
  feedback.textContent = message;
  feedback.classList.toggle("is-success", !isError);
}

function syncInputFiles() {
  const transfer = new DataTransfer();
  selectedImages.forEach((file) => transfer.items.add(file));
  fileInput.files = transfer.files;
}

function updateAnalyzeButtonState() {
  analyzeButton.disabled =
    analysisInProgress || selectedImages.length < MIN_IMAGES;
}

function renderSelectedFiles() {
  uploadTitle.textContent = selectedImages.length
    ? `Выбрано изображений: ${selectedImages.length}`
    : "Перетащи изображения сюда";

  uploadSubtitle.textContent = selectedImages.length
    ? selectedImages.map((file) => file.name).join(", ")
    : "или выбери файлы с компьютера";

  previewUrls.forEach((url) => URL.revokeObjectURL(url));
  previewUrls.clear();
  selectedFilesBox.replaceChildren();

  if (!selectedImages.length && !rejectedFiles.length) {
    updateAnalyzeButtonState();
    return;
  }

  const heading = document.createElement("p");
  heading.className = "selected-files-heading";
  heading.textContent = "ДОБАВЛЕННЫЕ РЕФЕРЕНСЫ";
  selectedFilesBox.append(heading);

  selectedImages.forEach((file, index) => {
    const item = document.createElement("div");
    item.className = "selected-file";

    const preview = document.createElement("img");
    preview.className = "selected-file-preview";
    const previewUrl = URL.createObjectURL(file);
    previewUrls.add(previewUrl);
    preview.src = previewUrl;
    preview.alt = `Превью ${file.name}`;

    const content = document.createElement("div");
    content.className = "selected-file-content";
    const name = document.createElement("span");
    name.textContent = `${index + 1}. ${file.name}`;

    const status = document.createElement("small");
    status.className = "file-status is-valid";
    status.textContent = "Готово к анализу";

    const remove = document.createElement("button");
    remove.type = "button";
    remove.className = "remove-file";
    remove.textContent = "Удалить";
    remove.setAttribute("aria-label", `Удалить ${file.name}`);

    remove.addEventListener("click", () => {
      selectedImages.splice(index, 1);
      syncInputFiles();
      renderSelectedFiles();
      setFeedback("");
    });

    content.append(name, status);
    item.append(preview, content, remove);
    selectedFilesBox.append(item);
  });

  rejectedFiles.forEach(({ name, error }) => {
    const item = document.createElement("div");
    item.className = "selected-file is-error";

    const content = document.createElement("div");
    content.className = "selected-file-content";
    content.append(
      createElement("span", "", name),
      createElement("small", "file-status is-error", error)
    );
    item.append(content);
    selectedFilesBox.append(item);
  });

  updateAnalyzeButtonState();
}

function addFiles(files) {
  const incoming = Array.from(files);
  const rejected = [];

  incoming.forEach((file) => {
    if (!ALLOWED_TYPES.includes(file.type)) {
      const error = "Формат не поддерживается";
      rejected.push(`${file.name}: ${error}`);
      rejectedFiles.push({ name: file.name, error });
    } else if (file.size > MAX_FILE_SIZE) {
      const error = "Размер больше 10 МБ";
      rejected.push(`${file.name}: ${error}`);
      rejectedFiles.push({ name: file.name, error });
    } else if (
      selectedImages.some(
        (item) => item.name === file.name && item.size === file.size
      )
    ) {
      // Не добавляем один и тот же файл повторно.
    } else if (selectedImages.length >= MAX_IMAGES) {
      const error = `Можно загрузить максимум ${MAX_IMAGES} изображений`;
      rejected.push(`${file.name}: ${error}`);
      rejectedFiles.push({ name: file.name, error });
    } else {
      selectedImages.push(file);
    }
  });

  syncInputFiles();
  renderSelectedFiles();

  results.hidden = true;
  latestAnalysis = null;

  setFeedback(rejected.join(". "), rejected.length > 0);
  updateAnalyzeButtonState();
}

fileInput.addEventListener("change", () => {
  addFiles(fileInput.files);
});

["dragenter", "dragover"].forEach((eventName) => {
  uploadZone.addEventListener(eventName, (event) => {
    event.preventDefault();
    uploadZone.classList.add("is-dragging");
  });
});

["dragleave", "drop"].forEach((eventName) => {
  uploadZone.addEventListener(eventName, (event) => {
    event.preventDefault();
    uploadZone.classList.remove("is-dragging");
  });
});

uploadZone.addEventListener("drop", (event) => {
  if (event.dataTransfer?.files?.length) {
    addFiles(event.dataTransfer.files);
  }
});

function createElement(tag, className, text) {
  const element = document.createElement(tag);

  if (className) element.className = className;

  if (text !== undefined && text !== null) {
    element.textContent = String(text);
  }

  return element;
}

function addList(parent, values, className = "result-list") {
  const list = createElement("ul", className);

  (Array.isArray(values) ? values : []).forEach((value) => {
    const text =
      typeof value === "string"
        ? value
        : value?.recommendation ||
          value?.category ||
          JSON.stringify(value);

    list.append(createElement("li", "", text));
  });

  parent.append(list);
}

function renderAnalysis(data) {
  results.replaceChildren();
  results.hidden = false;

  const heading = createElement("div", "results-heading");

  heading.append(
    createElement("span", "results-kicker", "DESIGNITY / AI ANALYSIS"),
    createElement("h2", "", "Результаты анализа")
  );

  results.append(heading);

  // ОБЩАЯ КОНЦЕПЦИЯ

  const summary = createElement("section", "result-card");

  summary.append(createElement("h3", "", "Общая концепция"));

  summary.append(
    createElement(
      "p",
      "",
      data.summary || "Общее описание не получено."
    )
  );

  results.append(summary);

  // АНАЛИЗ ОТДЕЛЬНЫХ РЕФЕРЕНСОВ

  const images = createElement("section", "result-section");

  images.append(createElement("h3", "", "Анализ референсов"));

  (data.images_analysis || []).forEach((image, index) => {
    const card = createElement("article", "result-card image-analysis");

    card.append(
      createElement("span", "result-index", `РЕФЕРЕНС ${index + 1}`)
    );

    card.append(
      createElement(
        "h4",
        "",
        image.image_name || `Изображение ${index + 1}`
      )
    );

    card.append(createElement("p", "", image.description || ""));

    const details = [
      ["Стиль", image.visual_style],
      ["Композиция", image.composition],
      ["Типографика", image.typography],
      ["Настроение", image.mood],
      [
        "Графические особенности",
        Array.isArray(image.graphic_features)
          ? image.graphic_features.join(", ")
          : image.graphic_features,
      ],
      [
        "Цвета",
        Array.isArray(image.colors)
          ? image.colors.join(", ")
          : image.colors,
      ],
    ];

    details.forEach(([label, value]) => {
      if (!value) return;

      const row = createElement("p", "analysis-detail");

      row.append(
        createElement("strong", "", `${label}: `),
        document.createTextNode(value)
      );

      card.append(row);
    });

    images.append(card);
  });

  results.append(images);

  // ОБЩИЕ ЧЕРТЫ И РАЗЛИЧИЯ

  const comparison = createElement("div", "results-grid");

  const common = createElement("section", "result-card");
  common.append(createElement("h3", "", "Общее между референсами"));
  addList(common, data.common_features);

  const differences = createElement("section", "result-card");
  differences.append(createElement("h3", "", "Различия"));
  addList(differences, data.differences);

  comparison.append(common, differences);
  results.append(comparison);

  // ЦВЕТОВАЯ ПАЛИТРА

  const palette = createElement("section", "result-card");

  palette.append(createElement("h3", "", "Цветовая палитра"));

  const swatches = createElement("div", "palette");

  (data.color_palette || []).forEach((item) => {
    const swatch = createElement("div", "palette-item");

    const color = createElement("span", "color-swatch");

    const hex = /^#[0-9a-fA-F]{6}$/.test(item.hex || "")
      ? item.hex
      : "#777777";

    color.style.backgroundColor = hex;

    swatch.append(
      color,
      createElement("strong", "", item.color || hex)
    );

    swatch.append(createElement("small", "", hex));

    if (item.usage) {
      swatch.append(createElement("small", "", item.usage));
    }

    swatches.append(swatch);
  });

  palette.append(swatches);
  results.append(palette);

  // ВЫБОР ХАРАКТЕРИСТИК

  const selection = createElement(
    "section",
    "result-card selection-card"
  );

  selection.append(
    createElement(
      "h3",
      "",
      "Выбери характеристики для своего проекта"
    )
  );

  selection.append(
    createElement(
      "p",
      "muted-result",
      "Отметь идеи, которые хочешь перенести в итоговую концепцию."
    )
  );

  const options = [];

  (data.common_features || []).forEach((value) => {
    options.push({
      label: value,
      group: "Общие черты",
    });
  });

  (data.images_analysis || []).forEach((image, index) => {
    const imageGroup = image.image_name || `Референс ${index + 1}`;
    const imageFeatures = [
      ["Стиль", image.visual_style],
      ["Композиция", image.composition],
      ["Типографика", image.typography],
      ["Настроение", image.mood],
      [
        "Графические особенности",
        Array.isArray(image.graphic_features)
          ? image.graphic_features.join(", ")
          : image.graphic_features,
      ],
    ];

    imageFeatures.forEach(([label, value]) => {
      if (!value) return;
      options.push({
        label: `${label}: ${value}`,
        group: imageGroup,
      });
    });
  });

  (data.style_keywords || []).forEach((value) => {
    options.push({
      label: value,
      group: "Ключевые слова",
    });
  });

  (data.design_recommendations || []).forEach((value) => {
    options.push({
      label: `${value.category ? `${value.category}: ` : ""}${
        value.recommendation || ""
      }`,
      group: "Рекомендации",
    });
  });

  (data.color_palette || []).forEach((value) => {
    options.push({
      label: `${value.color || value.hex} (${value.hex || ""}) — ${
        value.usage || "цвет палитры"
      }`,
      group: "Цвета",
    });
  });

  const uniqueOptions = [
    ...new Map(
      options
        .filter((item) => item.label.trim())
        .map((item) => [item.label, item])
    ).values(),
  ];

  const checkboxList = createElement("div", "characteristics-list");

  uniqueOptions.forEach((option) => {
    const label = createElement("label", "characteristic-option");

    const checkbox = document.createElement("input");
    checkbox.type = "checkbox";
    checkbox.name = "characteristic";
    checkbox.value = option.label;

    const copy = createElement("span", "");

    copy.append(createElement("small", "", option.group));
    copy.append(createElement("span", "", option.label));

    label.append(checkbox, copy);
    checkboxList.append(label);
  });

  if (!uniqueOptions.length) {
    checkboxList.append(
      createElement(
        "p",
        "muted-result",
        "ИИ не вернул список отдельных характеристик. Можно использовать общий бриф."
      )
    );
  }

  selection.append(checkboxList);

  const briefButton = createElement(
    "button",
    "brief-button",
    "Сформировать дизайн-бриф"
  );

  briefButton.type = "button";
  briefButton.disabled = true;
  selection.tabIndex = -1;
  const selectionFocusTarget = selection;

  const updateBriefButtonState = () => {
    briefButton.disabled = !checkboxList.querySelector("input:checked");
  };

  checkboxList.addEventListener("change", updateBriefButtonState);

  briefButton.addEventListener("click", () => {
    renderBrief(data, checkboxList, briefButton);
  });

  selection.append(briefButton);
  results.append(selection);

  if (Array.isArray(data.file_errors) && data.file_errors.length) {
    data.file_errors.forEach((item) => {
      if (!item?.image_name || !item?.error) return;
      if (!rejectedFiles.some((file) => file.name === item.image_name)) {
        rejectedFiles.push({ name: item.image_name, error: item.error });
      }
    });
    renderSelectedFiles();
  }

  results.scrollIntoView({
    behavior: "smooth",
    block: "start",
  });
}

// ФОРМИРОВАНИЕ ДИЗАЙН-БРИФА

async function renderBrief(data, checkboxList, briefButton) {
  const selected = Array.from(
    checkboxList.querySelectorAll("input:checked")
  ).map((input) => input.value);

  if (!selected.length) {
    setFeedback("Выбери хотя бы одну характеристику для дизайн-брифа.");
    return;
  }

  const originalButtonText = briefButton.textContent;

  briefButton.disabled = true;
  briefButton.textContent = "Формируем дизайн-бриф...";

  setFeedback(
    "Формируем концепцию с учётом выбранных характеристик.",
    false
  );

  try {
    const response = await fetch("/api/create-brief", {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
      },
      body: JSON.stringify({
        analysis: data,
        selected_features: selected,
        description: descriptionInput.value.trim(),
      }),
    });

    const payload = await response.json().catch(() => ({}));

    if (!response.ok || !payload.success) {
      throw new Error(
        payload.error || `Ошибка сервера (${response.status}).`
      );
    }

    const briefData = payload.data || {};

    const brief = createElement("section", "result-card brief-card");

    brief.append(createElement("h3", "", "Твой дизайн-бриф"));

    const editors = [];
    const fields = [
      {
        label: "Визуальное направление",
        value: [
          briefData.concept,
          briefData.visual_direction,
          `Целевая аудитория: ${briefData.target_audience || "Требует уточнения"}`,
        ].filter(Boolean).join("\n\n"),
      },
      {
        label: "Цветовая палитра",
        value: Array.isArray(briefData.color_palette)
          ? briefData.color_palette.map(
              (item) => `${item.color || "Цвет"} ${item.hex || ""} — ${item.usage || ""}`
            ).join("\n")
          : "Не указана",
      },
      {
        label: "Композиция",
        value: briefData.composition || "Не указана",
      },
      {
        label: "Стиль и настроение",
        value: [briefData.typography, briefData.mood].filter(Boolean).join("\n\n") || "Не указаны",
      },
      {
        label: "Рекомендуемые визуальные приёмы",
        value: [
          ...(Array.isArray(briefData.key_elements) ? briefData.key_elements : []),
          ...(Array.isArray(briefData.final_recommendations) ? briefData.final_recommendations : []),
        ].map((item) => `• ${item}`).join("\n") || "Не указаны",
      },
    ];

    const editorFields = createElement("div", "brief-fields");
    fields.forEach(({ label, value }) => {
      const field = createElement("div", "brief-field");
      const fieldLabel = createElement("label", "brief-field-label", label);
      const editor = document.createElement("textarea");
      const id = `brief-${editors.length + 1}`;
      editor.id = id;
      editor.className = "brief-editor";
      editor.rows = 5;
      editor.value = value;
      fieldLabel.htmlFor = id;
      field.append(fieldLabel, editor);
      editorFields.append(field);
      editors.push(editor);
    });
    brief.append(editorFields);

    const actions = createElement("div", "brief-actions");

    const back = createElement("button", "brief-button brief-button-secondary", "Вернуться к характеристикам");
    back.type = "button";
    back.addEventListener("click", () => {
      selectionFocusTarget?.focus();
      selection.scrollIntoView({ behavior: "smooth", block: "start" });
    });

    actions.append(back);
    brief.append(actions);

    const previous = results.querySelector(".brief-card");

    if (previous) {
      previous.remove();
    }

    results.append(brief);

    brief.scrollIntoView({
      behavior: "smooth",
      block: "start",
    });

    setFeedback(
      "Дизайн-бриф сформирован. Его можно редактировать.",
      false
    );
  } catch (error) {
    setFeedback(
      error.message ||
        "Не удалось сформировать дизайн-бриф. Попробуй ещё раз."
    );
  } finally {
    briefButton.disabled = false;
    briefButton.textContent = originalButtonText;
  }
}

// АНАЛИЗ РЕФЕРЕНСОВ

async function runAnalysis() {
  if (selectedImages.length < MIN_IMAGES) {
    setFeedback(
      `Для анализа добавь минимум ${MIN_IMAGES} изображения.`
    );
    return;
  }

  if (selectedImages.length > MAX_IMAGES) {
    setFeedback(
      `Можно загрузить максимум ${MAX_IMAGES} изображений.`
    );
    return;
  }

  const formData = new FormData();

  selectedImages.forEach((file) => {
    formData.append("images", file);
  });

  formData.append("description", descriptionInput.value.trim());

  analyzeButton.disabled = true;
  analysisInProgress = true;
  analyzeButton.textContent = "ИИ анализирует референсы...";

  setFeedback(
    "Анализируем референсы. Это может занять несколько минут.",
    false
  );

  results.hidden = true;

  try {
    const response = await fetch("/api/analyze", {
      method: "POST",
      body: formData,
    });

    const payload = await response.json().catch(() => ({}));

    if (!response.ok || !payload.success) {
      throw new Error(
        payload.error || `Ошибка сервера (${response.status}).`
      );
    }

    latestAnalysis = payload.data;

    renderAnalysis(latestAnalysis);

    setFeedback(
      Array.isArray(latestAnalysis.file_errors) && latestAnalysis.file_errors.length
        ? "Анализ завершён. Некоторые файлы исключены: проверь сообщения рядом с ними."
        : "Анализ завершён. Выбери характеристики и сформируй дизайн-бриф.",
      false
    );
  } catch (error) {
    setFeedback(
      error.message ||
        "Не удалось выполнить анализ. Попробуй ещё раз."
    );
  } finally {
    analysisInProgress = false;
    analyzeButton.disabled = false;
    analyzeButton.textContent = "Запустить анализ";
    updateAnalyzeButtonState();
  }
}

analyzeButton.addEventListener("click", runAnalysis);
