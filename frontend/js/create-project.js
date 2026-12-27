const uploadZone = document.querySelector("#upload-zone");
const fileInput = document.querySelector("#reference-input");
const objectFileInput = document.querySelector("#object-input");
const uploadTitle = document.querySelector("#upload-title");
const uploadSubtitle = document.querySelector("#upload-subtitle");
const analyzeButton = document.querySelector("#analyze-button");
const feedback = document.querySelector("#feedback");
const selectedFilesBox = document.querySelector("#selected-files");
const selectedObjectFilesBox = document.querySelector("#selected-object-files");
const descriptionInput = document.querySelector("#project-description");
const results = document.querySelector("#results");
const creationModeDescription = document.querySelector("#creation-mode-description");
const creationModeCards = document.querySelectorAll(".creation-mode-card");
const SETTINGS_STORAGE_KEY = "designity-settings-v1";
const DEFAULT_SETTINGS = { theme: "dark", language: "ru", defaultMode: "quick", saveHistory: true };
const UI_TRANSLATIONS = {
  "Создать проект": "Create project", "Мои проекты": "My projects", "История": "History", "Настройки": "Settings",
  "ОБЩЕЕ ПРОСТРАНСТВО": "PROJECT SPACE", "Твои": "Your", "проекты": "projects", "Один список для быстрых идей и профессиональной работы.": "One space for quick ideas and professional work.",
  "Новый проект": "New project", "Все": "All", "Пока нет проектов": "No projects yet", "Создай проект в Quick или Pro — он появится здесь.": "Create a Quick or Pro project and it will appear here.", "Создать первый проект": "Create your first project",
  "СОЗДАТЬ ПРОЕКТ": "CREATE PROJECT", "Фото объекта, референсы и понятные рекомендации": "An image, references, and clear suggestions", "Профессиональный проект и инструменты дизайнера": "A professional project and designer tools",
  "Загрузи референсы": "Upload references", "и начни": "and start", "создавать": "creating", "ЧТО ХОЧЕШЬ ИЗМЕНИТЬ? (НЕОБЯЗАТЕЛЬНО)": "WHAT WOULD YOU LIKE TO CHANGE? (OPTIONAL)",
  "Что это?": "What is it?", "Для кого это?": "Who is this for?", "Где будет использоваться?": "Where will it be used?", "(необязательно)": "(optional)", "Что важно сохранить?": "What should be preserved?", "ССЫЛКИ НА РЕФЕРЕНСЫ (НЕОБЯЗАТЕЛЬНО)": "REFERENCE LINKS (OPTIONAL)",
  "Например: родители, посетители кафе, одногруппники": "For example: parents, café visitors, classmates", "Например: афиша в помещении или пост в соцсетях": "For example: a poster indoors or a social media post",
  "Контекст задачи": "Task context", "Для кого": "Audience", "Где используют": "Where it will be used", "Задача": "Goal", "Что сохранить": "What to preserve",
  "ТЕКУЩИЙ ВАРИАНТ": "CURRENT VERSION", "Добавь текущий вариант": "Add the current version", "ВИЗУАЛЬНЫЕ РЕФЕРЕНСЫ": "VISUAL REFERENCES", "РЕФЕРЕНСЫ ДЛЯ ПРОЕКТА": "PROJECT REFERENCES", "Запустить анализ референсов": "Analyze references", "Проанализировать объект": "Analyze current version",
  "ПЕРСОНАЛЬНОЕ ПРОСТРАНСТВО": "PERSONAL SPACE", "Настройки Designity": "Designity settings", "Настрой приложение под свою работу.": "Set up Designity for the way you work.",
  "Внешний вид": "Appearance", "Выбери тему приложения.": "Choose the app theme.", "Тема": "Theme", "Тёмная": "Dark", "Светлая": "Light",
  "Язык": "Language", "Язык интерфейса и ответов ИИ.": "Language for the interface and AI responses.", "Русский": "Russian", "Режим по умолчанию": "Default mode", "Открывать выбранный режим при создании нового проекта.": "Use this mode when creating a new project.", "Предпочтительный режим": "Preferred mode",
  "История генераций": "Generation history", "Добавлять созданные брифы в общий список истории.": "Add created briefs to the shared history list.", "Сохранять брифы в истории": "Save briefs to history", "Настройки сохраняются автоматически в этом браузере.": "Settings are saved automatically in this browser.",
  "Анализ референсов": "Reference analysis", "Общее между референсами": "Common across references", "Различия": "Differences", "Цветовая палитра": "Color palette", "Выбери характеристики для своего проекта": "Choose characteristics for your project", "Отметь идеи, которые хочешь перенести в итоговую концепцию.": "Select ideas to include in the final concept.", "Сформировать дизайн-бриф": "Create design brief", "Визуальный бриф проекта": "Project design brief", "Редактировать текст брифа": "Edit brief text", "Вернуться к характеристикам": "Back to characteristics",
  "МОИ ПРОЕКТЫ": "MY PROJECTS", "Файлы проекта": "Project files", "Библиотека референсов": "Reference library", "Изображения, загруженные в этот проект. Ссылки на источники хранятся в материалах.": "Images uploaded to this project. Source links are stored in Materials.", "Референсов пока нет.": "No references yet.", "Материалы": "Materials", "К списку проектов": "Back to projects", "Открыть проект ↗": "Open project ↗", "Посмотреть результаты анализа": "View analysis results", "Загружаем проекты…": "Loading projects…", "Файлов пока нет.": "No files yet.", "Материал сохранён.": "Material saved.", "Удалить референс": "Remove reference", "Референс удалён.": "Reference removed.",
  "Визуальное направление": "Visual direction", "Композиция": "Composition", "Стиль и настроение": "Style and mood", "Рекомендуемые визуальные приёмы": "Recommended visual techniques", "Ключевые элементы": "Key elements", "Рекомендации к реализации": "Implementation recommendations", "Целевая аудитория": "Target audience",
  "Удалить": "Remove", "Сохранить": "Save", "Отмена": "Cancel", "Закрыть": "Close", "Создать": "Create", "Источники": "Sources",
  "Навигация": "Navigation", "Фильтр по режиму": "Filter by mode", "Режим создания проекта": "Project creation mode",
  "Покажи текущий вариант и референсы. Designity предложит несколько направлений улучшения и объяснит, что, как и где можно изменить.": "Show your current version and references. Designity will suggest improvement directions and explain what to change and why.",
  "Покажи текущий вариант и референсы, своими словами опиши задачу. При желании укажи, для кого и где будет использоваться материал. Designity предложит направления изменений и объяснит свой выбор.": "Show your current version and references, and describe the task in your own words. Optionally say who it is for and where it will be used. Designity will suggest changes and explain its recommendation.",
  "Загрузи 2–10 референсов или, если изображений нет, опиши проект и добавь ссылки для текстового предварительного направления. Содержимое сайтов по ссылкам ИИ не открывает.": "Upload 2–10 references, or describe the project and add links to get a preliminary text direction. AI does not open linked websites.",
  "Добавь идеи и примеры стиля, который тебе нравится.": "Add ideas and examples of styles you like.", "Добавь 1–3 примера стиля, который тебе нравится.": "Add 1–3 examples of a style you like.", "Собери изображения, которые задают визуальное направление проекта.": "Collect images that set the project's visual direction.",
  "Загрузи фото, макет или скриншот того, что хочешь улучшить. Можно добавить несколько изображений.": "Upload a photo, mockup, or screenshot of what you want to improve. You can add several images.",
  "Добавь 2–10 изображений. Если их пока нет, укажи описание проекта или ссылки — получишь предварительный анализ по тексту.": "Add 2–10 images. If you have none, enter a project description or links to get a preliminary text analysis.",
  "Добавь ссылки на Pinterest, Behance или другие источники — по одной на строку. Они сохранятся в материалах Pro-проекта.": "Add Pinterest, Behance, or other source links, one per line. They will be saved with the Pro project.",
  "Добавь хотя бы один визуальный референс для сравнения с объектом.": "Add at least one visual reference to compare with the current version.",
  "Текстовый анализ готов. Designity подготовил предварительное направление по описанию и сохранил источники.": "Text analysis is ready. Designity prepared a preliminary direction from your description and saved the sources.",
  "Настройки сохранены в этом браузере.": "Settings saved in this browser.", "Настройки не удалось сохранить в этом браузере.": "Could not save settings in this browser.",
  "Результаты анализа": "Analysis results", "Варианты улучшения": "Improvement directions", "Что видно на изображении": "What is visible", "Направления изменений": "Suggested changes", "Общая концепция": "Overall concept", "Выбери хотя бы одну характеристику для дизайн-брифа.": "Choose at least one characteristic for the design brief.",
  "Создай проект в Quick или Pro — он появится здесь.": "Create a Quick or Pro project and it will appear here.",
  "Анализ завершён. Некоторые файлы исключены: проверь сообщения рядом с ними.": "Analysis is complete. Some files were skipped; check the messages next to them.",
  "Quick-анализ готов. Designity выделил рекомендуемый вариант и показал альтернативы.": "Quick analysis is ready. Designity highlighted its recommended direction and alternatives.",
  "Анализ референсов готов. Выбери характеристики и сформируй дизайн-бриф.": "Reference analysis is ready. Choose characteristics to create a design brief.",
  "Проектный анализ завершён. Выбери характеристики и создай бриф.": "Project analysis is ready. Choose characteristics to create a brief.",
  "Формируем предварительное направление по тексту проекта.": "Preparing a preliminary direction from your project description.",
  "Анализируем референсы. Это может занять несколько минут.": "Analyzing references. This may take a few minutes.",
  "ИИ анализирует референсы...": "AI is analyzing references...", "Проанализировать объект": "Analyze current version",
  "Формируем дизайн-бриф...": "Creating design brief...", "Формируем концепцию с учётом выбранных характеристик.": "Creating a concept from the selected characteristics.",
  "Дизайн-бриф сформирован. Его можно редактировать.": "Design brief is ready to edit.", "Бриф создан. Сохранение в историю отключено в настройках.": "Brief created. Saving to history is disabled in Settings.",
  "Загрузка завершена": "Upload complete", "Удалить": "Remove", "Выбрать хотя бы одну характеристику для дизайн-брифа.": "Choose at least one characteristic for the design brief.",
  "Анализируем объект": "Analyzing current version", "Идёт загрузка…": "Uploading…", "Фото объекта": "Current version", "Визуальный референс": "Visual reference",
  "Опиши своими словами: что это, что хочется улучшить и что важно сохранить.": "Describe what it is, what you want to improve, and what should stay.",
  "Например: постер, рюкзак, экран приложения": "For example: a poster, backpack, or app screen", "Например: логотип, форму, основные функции": "For example: the logo, shape, or key functions",
  "Перетащи изображения сюда": "Drop images here", "или": "or", "выбери файлы": "choose files", "с компьютера": "from your computer",
  "Выбрано изображений:": "Images selected:", "ДОБАВЛЕННЫЕ РЕФЕРЕНСЫ": "ADDED REFERENCES", "Восстановить": "Restore", "Восстановить генерацию от": "Restore generation from", "Удалить запись от": "Delete entry from", "Удалить изображение": "Remove image",
  "Требует уточнения": "Needs clarification", "Кратко о задаче": "Brief description", "Выбери режим": "Choose a mode", "НОВАЯ РАБОТА": "NEW PROJECT", "Очистить всё": "Clear all", "История пуста. Сгенерируйте первый дизайн-бриф, чтобы он появился здесь.": "History is empty. Create your first design brief to see it here.",
  "ВЫБОР ИИ": "AI PICK", "СИЛЬНЫЙ РЕФЕРЕНС": "TOP REFERENCE", "ВИЗУАЛЬНАЯ ВЫРАЗИТЕЛЬНОСТЬ": "VISUAL IMPACT", "Почему:": "Why:", "Опирается на референсы:": "Based on references:", "Рекомендуем вариант": "AI recommends option",
  "Сохранение в историю отключено в настройках.": "Saving to history is disabled in Settings.", "Проект создан.": "Project created.", "Без описания": "No description", "Описание пока не добавлено.": "No description added yet.", "Пространство идей": "Idea space", "Рабочее пространство": "Workspace",
  "Moodboard": "Moodboard", "Перетащи карточки, добавляй заметки и собирай визуальное направление.": "Drag cards, add notes, and shape the visual direction.", "Добавить заметку": "Add note", "Сохранить доску": "Save board", "Открыть Moodboard": "Open Moodboard", "Убрать с доски": "Remove from board", "Запиши идею или наблюдение…": "Write an idea or observation…", "Текст заметки": "Note text", "Цвет заметки": "Note color", "Добавь референсы в проект или создай первую заметку.": "Add project references or create your first note.", "Сохраняем доску…": "Saving board…", "Доска сохранена в проекте.": "Board saved to project.", "Не удалось сохранить доску.": "Could not save board.", "Доска": "Board",
  "Удалить проект": "Delete project", "Удалить проект вместе со всеми файлами и материалами?": "Delete this project with all its files and materials?", "Color Studio": "Color Studio", "Настрой палитру проекта и сохрани её вместе с материалами.": "Adjust the project palette and save it with project materials.", "Добавить цвет": "Add color", "Сохранить палитру": "Save palette", "Палитра сохранена в проекте.": "Palette saved to project.", "Цвета извлечены из анализа проекта.": "Colors loaded from the project analysis.", "Нет цветов для палитры. Добавь цвет вручную.": "No palette colors yet. Add a color.", "Цвет": "Color", "Цвет без названия": "Unnamed color", "Применение цвета": "Color use", "Удалить цвет": "Remove color", "Не удалось сохранить палитру.": "Could not save palette.",
  "Typography Studio": "Typography Studio", "Настрой иерархию текста и сохрани систему для проекта.": "Tune the text hierarchy and save it with the project.", "Сохранить типографику": "Save typography", "Направление и рекомендации": "Direction and recommendations", "Например: выразительный заголовок, спокойный основной текст, хорошая читаемость": "For example: expressive headings, calm body text, high readability", "Заголовок проекта": "Project heading", "Пример основного текста для проверки читаемости и иерархии.": "Sample body text to check readability and hierarchy.", "АКЦЕНТ · 01": "ACCENT · 01", "Заголовок": "Heading", "Основной текст": "Body text", "Акцент": "Accent", "Шрифт": "Font", "Размер": "Size", "Типографика сохранена в проекте.": "Typography saved to project.", "Не удалось сохранить типографику.": "Could not save typography.", "Типографика из анализа": "Typography from analysis", "Материалы проекта учтены в брифе.": "Project tools were applied to the brief.", "Цвета, типографика и заметки Moodboard": "Palette, typography, and Moodboard notes",
  "Продолжить проект в Pro": "Continue this project in Pro", "Переводим Quick-проект в Pro…": "Opening the Quick project in Pro…", "Проект открыт в Pro. Все фото, анализы и материалы сохранены.": "Project opened in Pro. Its images, analyses, and materials are preserved.",
  "Оставить:": "Preserve:", "Компромисс:": "Trade-off:", "Сохранить направление": "Save direction", "Направление сохранено": "Direction saved", "Не удалось сохранить направление.": "Could not save direction.", "Продолжить с этим вариантом": "Continue with this direction", "Продолжи работу с направлением": "Continue working with direction", "Сохрани ограничения и не начинай анализ заново.": "Keep the constraints and do not restart the analysis.",
  "Последний выбранный вариант": "Most recently selected direction", "Сравни обновлённый вариант с исходником и выбранным направлением.": "Compare the updated version with the original and selected direction.",
  "Продолжить работу с ИИ": "Continue with AI", "Напиши, что изменилось или что нужно поправить. ИИ продолжит с учётом анализа, брифа и сохранённых решений проекта.": "Describe what changed or what to adjust. AI will continue using the project's analysis, brief, and saved decisions.", "Например: я поменял цвет фона, предложи новый акцент и проверь контраст": "For example: I changed the background color; suggest a new accent and check contrast", "Добавить обновлённое фото": "Attach an updated image", "Продолжить": "Continue", "Проверить обновление": "Review update", "Проверка итерации доступна в Quick-проектах.": "Iteration review is available in Quick projects.", "Добавь обновлённое фото, чтобы сравнить его с исходником.": "Attach an updated image to compare it with the original.", "Проверяем обновление относительно исходника и выбранного направления…": "Comparing the update with the original and selected direction…", "Напиши пожелание, чтобы продолжить работу.": "Describe what you want to continue.", "ИИ продолжает работу над проектом…": "AI is continuing the project…", "Прикреплённое фото": "Attached photo", "История продолжения появится здесь после первого сообщения.": "Project conversation will appear here after your first message.", "Фото с обновлением": "Updated photo", "Ты": "You"
};
const REVERSE_TRANSLATIONS = Object.fromEntries(Object.entries(UI_TRANSLATIONS).map(([ru, en]) => [en, ru]));

function readSettings() {
  try {
    const stored = JSON.parse(localStorage.getItem(SETTINGS_STORAGE_KEY) || "{}");
    return {
      theme: ["dark", "light"].includes(stored.theme) ? stored.theme : DEFAULT_SETTINGS.theme,
      language: ["ru", "en"].includes(stored.language) ? stored.language : DEFAULT_SETTINGS.language,
      defaultMode: ["quick", "pro"].includes(stored.defaultMode) ? stored.defaultMode : DEFAULT_SETTINGS.defaultMode,
      saveHistory: typeof stored.saveHistory === "boolean" ? stored.saveHistory : DEFAULT_SETTINGS.saveHistory,
    };
  } catch {
    return { ...DEFAULT_SETTINGS };
  }
}

let appSettings = readSettings();
function translateText(value) {
  const text = String(value ?? "");
  const trimmed = text.trim();
  if (appSettings.language === "en") {
    const option = trimmed.match(/^ВАРИАНТ (\d+)$/);
    const reference = trimmed.match(/^РЕФЕРЕНС (\d+)$/);
    if (option) return `OPTION ${option[1]}`;
    if (reference) return `REFERENCE ${reference[1]}`;
  } else {
    const option = trimmed.match(/^OPTION (\d+)$/);
    const reference = trimmed.match(/^REFERENCE (\d+)$/);
    if (option) return `ВАРИАНТ ${option[1]}`;
    if (reference) return `РЕФЕРЕНС ${reference[1]}`;
  }
  const dictionary = appSettings.language === "en" ? UI_TRANSLATIONS : REVERSE_TRANSLATIONS;
  const translated = dictionary[trimmed];
  if (!translated) return text;
  const prefix = text.match(/^\s*/)?.[0] || "";
  const suffix = text.match(/\s*$/)?.[0] || "";
  return `${prefix}${translated}${suffix}`;
}

function applyLanguage() {
  document.documentElement.lang = appSettings.language;
  const walker = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
  let node;
  while ((node = walker.nextNode())) node.nodeValue = translateText(node.nodeValue);
  document.querySelectorAll("[placeholder], [aria-label], [title]").forEach((element) => {
    ["placeholder", "aria-label", "title"].forEach((attribute) => {
      const value = element.getAttribute(attribute);
      if (value) element.setAttribute(attribute, translateText(value));
    });
  });
}

function saveSettings() {
  try {
    localStorage.setItem(SETTINGS_STORAGE_KEY, JSON.stringify(appSettings));
  } catch {
    setFeedback(translateText("Настройки не удалось сохранить в этом браузере."));
  }
  document.documentElement.dataset.theme = appSettings.theme;
  const themeColor = document.querySelector('meta[name="theme-color"]');
  if (themeColor) themeColor.content = appSettings.theme === "light" ? "#f3f0ed" : "#10100f";
  applyLanguage();
}

document.documentElement.dataset.theme = appSettings.theme;
applyLanguage();

const MIN_IMAGES = 2;
const MAX_IMAGES = 10;
const MAX_QUICK_REFERENCES = 3;
const MAX_QUICK_OBJECT_IMAGES = 1;
const MAX_FILE_SIZE = 10 * 1024 * 1024;
const ALLOWED_TYPES = ["image/jpeg", "image/png", "image/webp"];

let selectedImages = [];
let rejectedFiles = [];
let latestAnalysis = null;
let analysisInProgress = false;
let activeCreationMode = appSettings.defaultMode;
let activeProjectId = null;
let selectedObjectImages = [];
const previewUrls = new Set();

function setFeedback(message, isError = true) {
  feedback.textContent = translateText(message);
  feedback.classList.toggle("is-success", !isError);
}

creationModeCards.forEach((card) => {
  card.addEventListener("click", () => {
    if (activeCreationMode !== card.dataset.mode) activeProjectId = null;
    activeCreationMode = card.dataset.mode;
    creationModeCards.forEach((item) => {
      const selected = item === card;
      item.classList.toggle("is-selected", selected);
      item.setAttribute("aria-pressed", String(selected));
    });
    updateCreationModeUI();
  });
});

function updateCreationModeUI() {
  const isQuick = activeCreationMode === "quick";
  creationModeCards.forEach((card) => {
    const active = card.dataset.mode === activeCreationMode;
    card.classList.toggle("is-selected", active);
    card.setAttribute("aria-pressed", String(active));
  });
  document.querySelector("#quick-object-group").hidden = !isQuick;
  document.querySelector("#reference-label").textContent = translateText(isQuick ? "ВИЗУАЛЬНЫЕ РЕФЕРЕНСЫ" : "РЕФЕРЕНСЫ ДЛЯ ПРОЕКТА");
  document.querySelector("#reference-help").textContent = isQuick
    ? translateText("Добавь 1–3 примера стиля, который тебе нравится.")
    : translateText("Добавь 2–10 изображений. Если их пока нет, укажи описание проекта или ссылки — получишь предварительный анализ по тексту.");
  analyzeButton.textContent = translateText(isQuick ? "Проанализировать объект" : "Запустить анализ референсов");
  document.querySelector("#quick-context-fields").hidden = !isQuick;
  document.querySelector("#pro-reference-links").hidden = isQuick;
  creationModeDescription.textContent = translateText(isQuick
    ? "Покажи текущий вариант и референсы, своими словами опиши задачу. При желании укажи, для кого и где будет использоваться материал. Designity предложит направления изменений и объяснит свой выбор."
    : "Загрузи 2–10 референсов или, если изображений нет, опиши проект и добавь ссылки для текстового предварительного направления. Содержимое сайтов по ссылкам ИИ не открывает.");
  updateAnalyzeButtonState();
}

function syncInputFiles() {
  const transfer = new DataTransfer();
  selectedImages.forEach((file) => transfer.items.add(file));
  fileInput.files = transfer.files;
}

function updateAnalyzeButtonState() {
  const enoughReferences = activeCreationMode === "quick"
    ? selectedImages.length >= 1 && selectedImages.length <= MAX_QUICK_REFERENCES
    : selectedImages.length >= MIN_IMAGES || (
      selectedImages.length === 0 && (
        Boolean(descriptionInput.value.trim())
        || Boolean(document.querySelector("#pro-reference-urls").value.trim())
      )
    );
  const hasObject = activeCreationMode !== "quick" || selectedObjectImages.length > 0;
  analyzeButton.disabled = analysisInProgress || !enoughReferences || !hasObject;
}

descriptionInput.addEventListener("input", updateAnalyzeButtonState);
document.querySelector("#pro-reference-urls").addEventListener("input", updateAnalyzeButtonState);

function renderObjectFiles() {
  selectedObjectFilesBox.replaceChildren();
  selectedObjectImages.forEach((file, index) => {
    const item = createElement("div", "selected-file");
    const preview = document.createElement("img");
    preview.className = "selected-file-preview";
    const url = URL.createObjectURL(file);
    previewUrls.add(url);
    preview.src = url;
    preview.alt = `Текущий вариант ${file.name}`;
    const content = createElement("div", "selected-file-content");
    content.append(createElement("span", "", file.name), createElement("small", "file-status is-valid", "Текущий вариант"));
    const remove = createElement("button", "remove-file", "Удалить");
    remove.type = "button";
    remove.setAttribute("aria-label", `Удалить изображение ${file.name}`);
    remove.addEventListener("click", () => {
      selectedObjectImages.splice(index, 1);
      renderObjectFiles();
    });
    item.append(preview, content, remove);
    selectedObjectFilesBox.append(item);
  });
  updateAnalyzeButtonState();
}

function addObjectFiles(files) {
  const rejected = [];
  for (const file of Array.from(files)) {
    if (!ALLOWED_TYPES.includes(file.type)) rejected.push(`${file.name}: используйте JPG, PNG или WEBP`);
    else if (file.size > MAX_FILE_SIZE) rejected.push(`${file.name}: размер больше 10 МБ`);
    else if (selectedObjectImages.length >= MAX_QUICK_OBJECT_IMAGES) rejected.push(`${file.name}: добавь только одно фото текущего варианта`);
    else if (!selectedObjectImages.some((item) => item.name === file.name && item.size === file.size)) selectedObjectImages.push(file);
  }
  renderObjectFiles();
  if (rejected.length) setFeedback(rejected.join(". "));
}

objectFileInput.addEventListener("change", () => addObjectFiles(objectFileInput.files));
const objectUploadZone = document.querySelector("#object-upload-zone");
["dragenter", "dragover"].forEach((eventName) => objectUploadZone.addEventListener(eventName, (event) => {
  event.preventDefault();
  objectUploadZone.classList.add("is-dragging");
}));
["dragleave", "drop"].forEach((eventName) => objectUploadZone.addEventListener(eventName, (event) => {
  event.preventDefault();
  objectUploadZone.classList.remove("is-dragging");
}));
objectUploadZone.addEventListener("drop", (event) => {
  if (event.dataTransfer?.files?.length) addObjectFiles(event.dataTransfer.files);
});

function renderSelectedFiles() {
  uploadTitle.textContent = selectedImages.length
    ? `${translateText("Выбрано изображений:")} ${selectedImages.length}`
    : translateText("Перетащи изображения сюда");

  uploadSubtitle.textContent = selectedImages.length
    ? selectedImages.map((file) => file.name).join(", ")
    : `${translateText("или")} ${translateText("выбери файлы")} ${translateText("с компьютера")}`;

  previewUrls.forEach((url) => URL.revokeObjectURL(url));
  previewUrls.clear();
  selectedFilesBox.replaceChildren();

  if (!selectedImages.length && !rejectedFiles.length) {
    updateAnalyzeButtonState();
    return;
  }

  const heading = document.createElement("p");
  heading.className = "selected-files-heading";
  heading.textContent = translateText("ДОБАВЛЕННЫЕ РЕФЕРЕНСЫ");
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
    status.textContent = activeCreationMode === "quick" ? "Визуальный референс" : "Готово к анализу";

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
    const imageLimit = activeCreationMode === "quick" ? MAX_QUICK_REFERENCES : MAX_IMAGES;
    if (!ALLOWED_TYPES.includes(file.type)) {
      const error = "Неподдерживаемый формат. Используйте JPG, PNG или WEBP";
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
    } else if (selectedImages.length >= imageLimit) {
      const error = activeCreationMode === "quick"
        ? `Для быстрого Quick-анализа можно добавить максимум ${MAX_QUICK_REFERENCES} референса`
        : `Можно загрузить максимум ${MAX_IMAGES} изображений`;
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

updateCreationModeUI();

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
    element.textContent = translateText(text);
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

  if (data.source_note) {
    results.append(createElement("aside", "analysis-source-note", data.source_note));
  }

  if (data.object_analysis) {
    const quickContext = data.quick_context && typeof data.quick_context === "object"
      ? data.quick_context
      : null;
    if (quickContext) {
      const contextItems = [
        ["Что это", quickContext.object_type],
        ["Для кого", quickContext.audience],
        ["Где используют", quickContext.use_context],
        ["Задача", quickContext.task],
        ["Что сохранить", quickContext.keep],
      ].filter(([, value]) => String(value || "").trim());
      if (contextItems.length) {
        const contextCard = createElement("aside", "quick-context-summary");
        contextCard.append(createElement("strong", "", translateText("Контекст задачи")));
        const contextList = createElement("dl", "quick-context-summary-list");
        contextItems.forEach(([label, value]) => {
          contextList.append(
            createElement("dt", "", translateText(label)),
            createElement("dd", "", String(value).trim()),
          );
        });
        contextCard.append(contextList);
        results.append(contextCard);
      }
    }
    const referenceNames = (data.images_analysis || []).map((image) => image.image_name || "Референс");
    const directions = Array.isArray(data.object_analysis.directions) ? data.object_analysis.directions : [];
    const recommendedDirection = Number.isInteger(data.object_analysis.recommended_direction)
      && data.object_analysis.recommended_direction >= 1
      && data.object_analysis.recommended_direction <= directions.length
      ? data.object_analysis.recommended_direction
      : (directions.length ? 1 : 0);
    const recommendedTitle = directions[recommendedDirection - 1]?.title || `Вариант ${recommendedDirection}`;
    if (recommendedDirection) {
      const recommendation = createElement("aside", "quick-ai-pick");
      recommendation.append(
        createElement("span", "quick-ai-pick-label", translateText("ВЫБОР ИИ")),
        createElement("strong", "", `${translateText("Рекомендуем вариант")} ${recommendedDirection}: ${recommendedTitle}`),
        createElement("p", "", data.object_analysis.recommended_reason || "Он лучше всего соответствует задаче и пожеланиям.")
      );
      results.append(recommendation);
    }
    const objectCard = createElement("section", "result-card object-analysis-card");
    objectCard.append(createElement("h3", "", "Варианты улучшения"));
    objectCard.append(createElement("p", "", data.object_analysis.summary || "Анализ объекта не получен."));
    if (Array.isArray(data.object_analysis.observations) && data.object_analysis.observations.length) {
      objectCard.append(createElement("h4", "", "Что видно на изображении"));
      addList(objectCard, data.object_analysis.observations);
    }
    if (directions.length) {
      objectCard.append(createElement("h4", "", "Варианты для твоего изображения"));
      directions.forEach((item, index) => {
        const isRecommended = index + 1 === recommendedDirection;
        const direction = createElement("article", `object-recommendation quick-direction${isRecommended ? " is-ai-recommended" : ""}`);
        direction.append(createElement("span", "result-index", `ВАРИАНТ ${index + 1}`));
        if (isRecommended) direction.append(createElement("span", "quick-ai-badge", translateText("ВЫБОР ИИ")));
        direction.append(createElement("h4", "", item.title || `Направление ${index + 1}`));
        if (item.concept) direction.append(createElement("p", "", item.concept));
        const steps = Array.isArray(item.changes) ? item.changes : [];
        steps.forEach((change) => {
          const changeRow = createElement("div", "quick-change");
          changeRow.append(createElement("strong", "", change.area || "Элемент"));
          changeRow.append(createElement("p", "", change.action || ""));
          if (change.reason) changeRow.append(createElement("small", "", `${translateText("Почему:")} ${change.reason}`));
          if (Array.isArray(change.reference_indices) && change.reference_indices.length) {
            const linkedReferences = change.reference_indices
              .filter((referenceIndex) => Number.isInteger(referenceIndex) && referenceIndex > 0 && referenceIndex <= referenceNames.length)
              .map((referenceIndex) => `${referenceIndex}. ${referenceNames[referenceIndex - 1]}`);
            if (linkedReferences.length) {
              changeRow.append(createElement("small", "", `${translateText("Опирается на референсы:")} ${linkedReferences.join("; ")}`));
            }
          }
          direction.append(changeRow);
        });
        if (Array.isArray(item.preserve) && item.preserve.length) {
          const preserve = createElement("p", "quick-direction-note");
          preserve.append(createElement("strong", "", `${translateText("Оставить:")} `), document.createTextNode(item.preserve.join("; ")));
          direction.append(preserve);
        }
        if (item.tradeoff) {
          const tradeoff = createElement("p", "quick-direction-note");
          tradeoff.append(createElement("strong", "", `${translateText("Компромисс:")} `), document.createTextNode(item.tradeoff));
          direction.append(tradeoff);
        }
        const directionActions = createElement("div", "quick-direction-actions");
        const saveDirection = createElement("button", "quick-direction-button", translateText("Сохранить направление"));
        saveDirection.type = "button";
        saveDirection.addEventListener("click", async () => {
          saveDirection.disabled = true;
          try {
            const response = await fetch(`/api/projects/${activeProjectId}/artifacts`, {
              method: "POST",
              headers: { "Content-Type": "application/json" },
              body: JSON.stringify({ kind: "quick_direction", payload: { index: index + 1, direction: item, recommended: isRecommended } }),
            });
            const payload = await response.json();
            if (!response.ok || !payload.success) throw new Error(payload.error || "Не удалось сохранить направление.");
            saveDirection.textContent = translateText("Направление сохранено");
          } catch (error) {
            saveDirection.disabled = false;
            saveDirection.textContent = error.message || translateText("Не удалось сохранить направление.");
          }
        });
        const continueDirection = createElement("button", "quick-direction-button is-secondary", translateText("Продолжить с этим вариантом"));
        continueDirection.type = "button";
        continueDirection.addEventListener("click", async () => {
          const requestText = `${translateText("Продолжи работу с направлением")}: ${item.title || `Вариант ${index + 1}`}\n${item.concept || ""}\n${steps.map((change) => `• ${change.area}: ${change.action} (${change.reason})`).join("\n")}\n${translateText("Сохрани ограничения и не начинай анализ заново.")}`;
          await openProjectWorkspace(activeProjectId);
          const chatInput = document.querySelector("#project-chat-message");
          chatInput.value = requestText;
          chatInput.focus();
          chatInput.scrollIntoView({ behavior: "smooth", block: "center" });
        });
        directionActions.append(saveDirection, continueDirection);
        direction.append(directionActions);
        objectCard.append(direction);
      });
    }
    const recommendations = Array.isArray(data.object_analysis.recommendations)
      ? data.object_analysis.recommendations
      : [];
    recommendations.forEach((item) => {
      if (!item || typeof item !== "object") return;
      const recommendation = createElement("article", "object-recommendation");
      recommendation.append(createElement("strong", "", item.category || "Идея"));
      recommendation.append(createElement("p", "", item.recommendation || ""));
      if (item.reason) recommendation.append(createElement("small", "", `Почему: ${item.reason}`));
      objectCard.append(recommendation);
    });
    if (Array.isArray(data.object_analysis.color_suggestions) && data.object_analysis.color_suggestions.length) {
      objectCard.append(createElement("h4", "", "Цветовые идеи"));
      const colorIdeas = createElement("div", "quick-color-ideas");
      data.object_analysis.color_suggestions.forEach((item) => {
        const color = createElement("article", "quick-color-idea");
        const hex = /^#[0-9a-fA-F]{6}$/.test(item.hex || "") ? item.hex : "#777777";
        const swatch = createElement("span", "quick-color-swatch");
        swatch.style.backgroundColor = hex;
        color.append(swatch, createElement("strong", "", item.name || hex), createElement("small", "", item.usage || ""));
        colorIdeas.append(color);
      });
      objectCard.append(colorIdeas);
    }
    if (Array.isArray(data.object_analysis.constraints) && data.object_analysis.constraints.length) {
      objectCard.append(createElement("h4", "", "Что стоит проверить на месте"));
      addList(objectCard, data.object_analysis.constraints);
    }
    results.append(objectCard);

    if (Array.isArray(data.file_errors) && data.file_errors.length) {
      data.file_errors.forEach((item) => {
        if (!item?.image_name || !item?.error) return;
        if (!rejectedFiles.some((file) => file.name === item.image_name)) {
          rejectedFiles.push({ name: item.image_name, error: item.error });
        }
      });
      renderSelectedFiles();
    }
    results.scrollIntoView({ behavior: "smooth", block: "start" });
    return;
  }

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

  const referenceRanking = (data.images_analysis || [])
    .map((image, index) => ({ index, score: Number(image.visual_score) || 0 }))
    .filter((item) => item.score >= 4)
    .sort((left, right) => right.score - left.score)
    .slice(0, 2);
  const strongestReferences = new Set(referenceRanking.map((item) => item.index));
  if (strongestReferences.size) {
    images.append(createElement("p", "reference-ranking-note", "ИИ выделил наиболее выразительные референсы по ясности композиции, заметности визуального приёма и соответствию задаче."));
  }

  (data.images_analysis || []).forEach((image, index) => {
    const isStrongest = strongestReferences.has(index);
    const card = createElement("article", `result-card image-analysis${isStrongest ? " is-strong-reference" : ""}`);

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

    const score = Math.max(1, Math.min(5, Number(image.visual_score) || 3));
    card.append(createElement("p", isStrongest ? "reference-strength is-highlighted" : "reference-strength",
      `${translateText(isStrongest ? "СИЛЬНЫЙ РЕФЕРЕНС" : "ВИЗУАЛЬНАЯ ВЫРАЗИТЕЛЬНОСТЬ")} · ${score}/5${image.visual_score_reason ? ` — ${image.visual_score_reason}` : ""}`));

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

async function renderBrief(data, checkboxList, briefButton, savedBriefData = null) {
  const selected = Array.from(
    checkboxList.querySelectorAll("input:checked")
  ).map((input) => input.value);

  if (!selected.length) {
    setFeedback("Выбери хотя бы одну характеристику для дизайн-брифа.");
    return;
  }

  const originalButtonText = briefButton.textContent;

  briefButton.disabled = true;
  briefButton.textContent = translateText("Формируем дизайн-бриф...");

  setFeedback(
    "Формируем концепцию с учётом выбранных характеристик.",
    false
  );

  try {
    let briefData = savedBriefData;

    // При восстановлении используем сохранённый бриф напрямую.
    // Запрос к ИИ выполняется только при обычном создании нового брифа.
    if (!briefData) {
      let projectContext = null;
      if (activeProjectId) {
        try {
          const projectResponse = await fetch(`/api/projects/${activeProjectId}`);
          const projectPayload = await projectResponse.json();
          if (projectResponse.ok && projectPayload.success) {
            const artifacts = projectPayload.data.artifacts || [];
            const paletteArtifact = artifacts.find((item) => item.kind === "palette");
            const typographyArtifact = artifacts.find((item) => item.kind === "typography");
            const moodboardArtifact = artifacts.find((item) => item.kind === "moodboard");
            projectContext = {
              palette: paletteArtifact?.payload?.colors || data.color_palette || [],
              typography: typographyArtifact?.payload || data.typography || {},
              moodboard_notes: (moodboardArtifact?.payload?.items || [])
                .filter((item) => item.type === "note" && item.text?.trim())
                .map((item) => item.text.trim()),
            };
          }
        } catch (error) {
          console.warn("Не удалось загрузить сохранённые инструменты проекта для брифа.", error);
        }
      }
      const response = await fetch("/api/create-brief", {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
        },
        body: JSON.stringify({
          analysis: data,
          selected_features: selected,
          description: descriptionInput.value.trim(),
          language: appSettings.language,
          project_context: projectContext,
        }),
      });

      const payload = await response.json().catch(() => ({}));

      if (!response.ok || !payload.success) {
        throw new Error(
          payload.error || `Ошибка сервера (${response.status}).`
        );
      }

      briefData = payload.data || {};
    }

    if (latestAnalysis && activeProjectId) {
      const savedBrief = await fetch(`/api/projects/${activeProjectId}/artifacts`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ kind: "brief", payload: briefData }),
      });
      const savedPayload = await savedBrief.json().catch(() => ({}));
      if (!savedBrief.ok || !savedPayload.success) {
        throw new Error(savedPayload.error || "Не удалось сохранить бриф в проекте.");
      }
    }

    const brief = createElement("section", "result-card brief-card");

    brief.append(createElement("h3", "", "Визуальный бриф проекта"));
    brief.append(createElement("p", "brief-intro", "Единое направление, собранное из выбранных референсов. Текст и рекомендации можно отредактировать."));
    const appliedTools = briefData.project_context_applied;
    if (appliedTools && (appliedTools.palette_count || appliedTools.typography_applied || appliedTools.moodboard_notes_count)) {
      brief.append(createElement("aside", "brief-project-tools-note", "Материалы проекта учтены в брифе."));
    }

    const briefHero = createElement("section", "brief-hero");
    briefHero.append(createElement("span", "brief-hero-kicker", "КОНЦЕПЦИЯ"));
    briefHero.append(createElement("h4", "", briefData.concept || briefData.visual_direction || "Визуальное направление проекта"));
    if (briefData.target_audience && briefData.target_audience !== "Требует уточнения") {
      briefHero.append(createElement("p", "", `Для кого: ${briefData.target_audience}`));
    }
    brief.append(briefHero);

    const paletteData = Array.isArray(briefData.color_palette) ? briefData.color_palette : [];
    if (paletteData.length) {
      const palettePanel = createElement("section", "brief-visual-panel brief-palette-panel");
      palettePanel.append(createElement("h4", "", "Цветовая палитра"));
      const paletteStrip = createElement("div", "brief-palette-strip");
      paletteData.forEach((item) => {
        const color = createElement("article", "brief-palette-color");
        const hex = /^#[0-9a-fA-F]{6}$/.test(item.hex || "") ? item.hex : "#777777";
        const swatch = createElement("span", "brief-palette-swatch");
        swatch.style.backgroundColor = hex;
        color.append(swatch, createElement("strong", "", item.color || hex), createElement("small", "", `${hex}${item.usage ? ` · ${item.usage}` : ""}`));
        paletteStrip.append(color);
      });
      palettePanel.append(paletteStrip);
      brief.append(palettePanel);
    }

    const briefColumns = createElement("div", "brief-visual-grid");
    [
      ["Композиция", briefData.composition],
      ["Типографика", briefData.typography],
      ["Настроение", briefData.mood],
      ["Визуальное направление", briefData.visual_direction],
    ].filter(([, value]) => value).forEach(([title, value]) => {
      const panel = createElement("article", "brief-visual-panel");
      panel.append(createElement("h4", "", title), createElement("p", "", value));
      briefColumns.append(panel);
    });
    if (briefColumns.childElementCount) brief.append(briefColumns);

    const briefLists = createElement("div", "brief-visual-grid");
    [
      ["Ключевые элементы", briefData.key_elements],
      ["Рекомендации к реализации", briefData.final_recommendations],
    ].filter(([, values]) => Array.isArray(values) && values.length).forEach(([title, values]) => {
      const panel = createElement("article", "brief-visual-panel");
      panel.append(createElement("h4", "", title));
      addList(panel, values, "brief-result-list");
      briefLists.append(panel);
    });
    if (briefLists.childElementCount) brief.append(briefLists);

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
    const editDetails = document.createElement("details");
    editDetails.className = "brief-edit-details";
    editDetails.append(createElement("summary", "", "Редактировать текст брифа"), editorFields);
    brief.append(editDetails);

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
  if (activeCreationMode === "quick" && !selectedObjectImages.length) {
    setFeedback("Для Quick Mode добавь хотя бы одно фото объекта.");
    return;
  }
  if (activeCreationMode === "quick" && selectedImages.length < 1) {
    setFeedback("Добавь хотя бы один визуальный референс для сравнения с объектом.");
    return;
  }
  if (activeCreationMode === "quick" && selectedImages.length > MAX_QUICK_REFERENCES) {
    setFeedback(`Для быстрого Quick-анализа можно добавить максимум ${MAX_QUICK_REFERENCES} референса.`);
    return;
  }
  const hasTextFallback = Boolean(descriptionInput.value.trim()
    || document.querySelector("#pro-reference-urls").value.trim());
  if (activeCreationMode === "pro" && selectedImages.length < MIN_IMAGES
      && !(selectedImages.length === 0 && hasTextFallback)) {
    setFeedback(`Для анализа по изображениям добавь минимум ${MIN_IMAGES} референса. Без изображений укажи описание проекта или ссылку.`);
    return;
  }
  if (selectedImages.length > MAX_IMAGES) {
    setFeedback(
      `Можно загрузить максимум ${MAX_IMAGES} изображений.`
    );
    return;
  }

  let proReferenceUrls = [];
  if (activeCreationMode === "pro") {
    const rawUrls = document.querySelector("#pro-reference-urls").value
      .split(/\r?\n/).map((value) => value.trim()).filter(Boolean);
    try {
      proReferenceUrls = [...new Set(rawUrls.map((value) => {
        const parsed = new URL(value);
        if (!["http:", "https:"].includes(parsed.protocol)) throw new Error();
        return parsed.href;
      }))];
    } catch {
      setFeedback("Проверь ссылки: каждая должна начинаться с http:// или https://.");
      return;
    }
  }

  const formData = new FormData();
  let projectId = activeProjectId;

  try {
    const projectData = {
      name: descriptionInput.value.trim().slice(0, 120) || (activeCreationMode === "quick" ? "Новый Quick проект" : "Новый Pro проект"),
      description: descriptionInput.value.trim(),
      mode: activeCreationMode,
    };
    let projectResponse = null;
    if (projectId) {
      projectResponse = await fetch(`/api/projects/${projectId}`, {
        method: "PATCH", headers: { "Content-Type": "application/json" }, body: JSON.stringify(projectData),
      });
      if (projectResponse.status === 404) projectId = null;
    }
    if (!projectId) {
      projectResponse = await fetch("/api/projects", {
        method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(projectData),
      });
    }
    const projectPayload = await projectResponse.json();
    if (!projectResponse.ok || !projectPayload.success) {
      throw new Error(projectPayload.error || "Не удалось сохранить проект.");
    }
    projectId = projectPayload.data.id;
    activeProjectId = projectId;
    if (proReferenceUrls.length) {
      await Promise.all(proReferenceUrls.map(async (url) => {
        const response = await fetch(`/api/projects/${projectId}/artifacts`, {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ kind: "reference_link", payload: { url } }),
        });
        if (!response.ok) throw new Error("Не удалось сохранить одну из ссылок на референсы.");
      }));
    }
    for (const [kind, files] of [["object", selectedObjectImages], ["reference", selectedImages]]) {
      if (!files.length) continue;
      const assetData = new FormData();
      files.forEach((file) => assetData.append("files", file));
      assetData.append("kind", kind);
      assetData.append("replace", "1");
      const assetResponse = await fetch(`/api/projects/${projectId}/assets`, { method: "POST", body: assetData });
      const assetPayload = await assetResponse.json();
      if (!assetResponse.ok || !assetPayload.success) {
        throw new Error(assetPayload.error || "Не удалось сохранить изображения проекта.");
      }
    }
  } catch (error) {
    setFeedback(error.message || "Не удалось сохранить проект.");
    return;
  }

  selectedImages.forEach((file) => {
    formData.append("images", file);
  });
  selectedObjectImages.forEach((file) => formData.append("object_images", file));

  formData.append("description", descriptionInput.value.trim());
  formData.append("language", appSettings.language);
  if (activeCreationMode === "pro" && !selectedImages.length) {
    document.querySelector("#pro-reference-urls").value
      .split(/\r?\n/).map((value) => value.trim()).filter(Boolean)
      .forEach((url) => formData.append("reference_urls", url));
  }
  if (activeCreationMode === "quick") {
    formData.append("context_type", document.querySelector("#quick-context-type").value.trim());
    formData.append("context_audience", document.querySelector("#quick-context-audience").value.trim());
    formData.append("context_use", document.querySelector("#quick-context-use").value.trim());
    formData.append("context_keep", document.querySelector("#quick-context-keep").value.trim());
  }
  formData.append("project_id", projectId);
  formData.append("mode", activeCreationMode);

  analyzeButton.disabled = true;
  analysisInProgress = true;
  analyzeButton.textContent = translateText("ИИ анализирует референсы...");

  setFeedback(
    selectedImages.length
      ? "Анализируем референсы. Это может занять несколько минут."
      : "Формируем предварительное направление по тексту проекта.",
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

    const artifactResponse = await fetch(`/api/projects/${projectId}/artifacts`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ kind: "analysis", payload: latestAnalysis }),
    });
    const artifactPayload = await artifactResponse.json().catch(() => ({}));
    if (!artifactResponse.ok || !artifactPayload.success) {
      throw new Error(artifactPayload.error || "Анализ завершён, но не удалось сохранить его в проекте.");
    }

    renderAnalysis(latestAnalysis);

    setFeedback(
      Array.isArray(latestAnalysis.file_errors) && latestAnalysis.file_errors.length
        ? "Анализ завершён. Некоторые файлы исключены: проверь сообщения рядом с ними."
        : (activeCreationMode === "quick"
          ? "Quick-анализ готов. Designity выделил рекомендуемый вариант и показал альтернативы."
          : "Анализ референсов готов. Выбери характеристики и сформируй дизайн-бриф."),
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
    analyzeButton.textContent = translateText(activeCreationMode === "quick" ? "Проанализировать объект" : "Запустить анализ референсов");
    updateAnalyzeButtonState();
  }
}

analyzeButton.addEventListener("click", runAnalysis);

// ===================== ИСТОРИЯ ГЕНЕРАЦИЙ =====================

const historySection = document.querySelector("#history");
const historyList = document.querySelector("#history-list");
const historyEmpty = document.querySelector("#history-empty");
const historyClearButton = document.querySelector("#history-clear-button");
const navHistoryLink = document.querySelector('a[href="#history"]');
const navCreateLink = document.querySelector('a[href="#create"]');
const navProjectsLink = document.querySelector('a[href="#projects"]');
const navSettingsLink = document.querySelector('a[href="#settings"]');
const projectsSection = document.querySelector("#projects");
const settingsSection = document.querySelector("#settings");
const projectsList = document.querySelector("#projects-list");
const projectsEmpty = document.querySelector("#projects-empty");
const projectsCount = document.querySelector("#projects-count");
const projectDialog = document.querySelector("#project-dialog");
const projectForm = document.querySelector("#project-form");
const projectFormError = document.querySelector("#project-form-error");
const projectsToolbar = document.querySelector(".projects-toolbar");
const projectsGrid = document.querySelector("#projects-list");
const projectsSummary = document.querySelector("#projects-summary");

let historyEntries = [];
let savedProjects = [];
let selectedProjectMode = "all";
let currentMoodboardProjectId = null;
let currentMoodboardArtifactId = null;
let currentMoodboardItems = [];
let currentPaletteArtifactId = null;
let currentPalette = [];
let currentTypographyArtifactId = null;
let currentTypography = { style: "", recommendations: "", roles: [] };
let activeWorkspaceProjectId = null;
let pendingIterationReview = false;
const TYPE_FAMILIES = ["system-ui, sans-serif", "Arial, sans-serif", "Georgia, serif", "Trebuchet MS, sans-serif", "Courier New, monospace"];
const DEFAULT_TYPE_ROLES = [
  { role: "heading", family: "Georgia, serif", size: 40 },
  { role: "body", family: "system-ui, sans-serif", size: 16 },
  { role: "accent", family: "Arial, sans-serif", size: 13 },
];

function renderTypographyStudio() {
  const list = document.querySelector("#typography-studio-roles");
  list.replaceChildren();
  const notes = document.querySelector("#typography-studio-notes");
  notes.value = [currentTypography.style, currentTypography.recommendations].filter(Boolean).join("\n\n");
  notes.oninput = () => { currentTypography.style = notes.value; currentTypography.recommendations = ""; };
  const savedRoles = Array.isArray(currentTypography.roles) ? currentTypography.roles : [];
  currentTypography.roles = DEFAULT_TYPE_ROLES.map((defaults) => ({
    ...defaults,
    ...(savedRoles.find((role) => role.role === defaults.role) || {}),
  }));
  currentTypography.roles.forEach((role) => {
    const row = createElement("article", "typography-role-row");
    row.append(createElement("strong", "typography-role-label", ({ heading: "Заголовок", body: "Основной текст", accent: "Акцент" })[role.role]));
    const familyLabel = createElement("label", "typography-control");
    familyLabel.append(createElement("span", "", "Шрифт"));
    const family = document.createElement("select");
    TYPE_FAMILIES.forEach((font) => { const option = document.createElement("option"); option.value = font; option.textContent = font.split(",")[0]; family.append(option); });
    family.value = TYPE_FAMILIES.includes(role.family) ? role.family : "system-ui, sans-serif";
    family.addEventListener("change", () => { role.family = family.value; updateTypographyPreview(); });
    familyLabel.append(family);
    const sizeLabel = createElement("label", "typography-control");
    sizeLabel.append(createElement("span", "", `${translateText("Размер")}: ${role.size} px`));
    const size = document.createElement("input");
    size.type = "range"; size.min = "10"; size.max = role.role === "heading" ? "72" : "32"; size.value = String(role.size);
    size.addEventListener("input", () => { role.size = Number(size.value); sizeLabel.querySelector("span").textContent = `${translateText("Размер")}: ${role.size} px`; updateTypographyPreview(); });
    sizeLabel.append(size);
    row.append(familyLabel, sizeLabel);
    list.append(row);
  });
  updateTypographyPreview();
}

function updateTypographyPreview() {
  const preview = document.querySelector("#typography-sample");
  const [heading, body, accent] = currentTypography.roles;
  if (!heading || !body || !accent) return;
  preview.querySelector("strong").style.cssText = `font-family:${heading.family};font-size:${heading.size}px`;
  preview.querySelector("p").style.cssText = `font-family:${body.family};font-size:${body.size}px`;
  preview.querySelector("span").style.cssText = `font-family:${accent.family};font-size:${accent.size}px`;
}

function renderProjectChat(messages, projectId) {
  const log = document.querySelector("#project-chat-messages");
  log.replaceChildren();
  if (!messages.length) {
    log.append(createElement("p", "workspace-muted project-chat-empty", "История продолжения появится здесь после первого сообщения."));
    return;
  }
  messages.forEach((message) => {
    if (!message || !["user", "assistant"].includes(message.role)) return;
    const bubble = createElement("article", `project-chat-message is-${message.role}`);
    bubble.append(createElement("span", "project-chat-role", message.role === "user" ? "Ты" : "Designity AI"));
    bubble.append(createElement("p", "", message.content || ""));
    if (message.image_asset_id) {
      const image = document.createElement("img");
      image.src = `/api/projects/${projectId}/assets/${message.image_asset_id}?inline=1`;
      image.alt = translateText("Фото с обновлением");
      image.loading = "lazy";
      bubble.append(image);
    }
    log.append(bubble);
  });
  log.scrollTop = log.scrollHeight;
}

async function submitProjectChat(event) {
  event.preventDefault();
  const messageInput = document.querySelector("#project-chat-message");
  const imageInput = document.querySelector("#project-chat-image");
  const send = document.querySelector("#project-chat-send");
  const status = document.querySelector("#project-chat-status");
  const message = messageInput.value.trim();
  if (pendingIterationReview && !imageInput.files[0]) {
    status.textContent = translateText("Добавь обновлённое фото, чтобы сравнить его с исходником.");
    pendingIterationReview = false;
    return;
  }
  if (!activeWorkspaceProjectId || !message) {
    if (!message) status.textContent = translateText("Напиши пожелание, чтобы продолжить работу.");
    return;
  }
  const formData = new FormData();
  formData.append("message", message);
  formData.append("language", appSettings.language);
  if (pendingIterationReview) formData.append("review_iteration", "1");
  if (imageInput.files[0]) formData.append("image", imageInput.files[0]);
  send.disabled = true;
  messageInput.disabled = true;
  status.textContent = translateText(pendingIterationReview
    ? "Проверяем обновление относительно исходника и выбранного направления…"
    : "ИИ продолжает работу над проектом…");
  try {
    const response = await fetch(`/api/projects/${activeWorkspaceProjectId}/continue`, { method: "POST", body: formData });
    const payload = await response.json();
    if (!response.ok || !payload.success) throw new Error(payload.error || "Не удалось продолжить работу над проектом.");
    renderProjectChat(payload.data.messages || [], activeWorkspaceProjectId);
    messageInput.value = "";
    imageInput.value = "";
    document.querySelector("#project-chat-file-name").textContent = "";
    status.textContent = "";
  } catch (error) {
    status.textContent = error.message || "Не удалось продолжить работу над проектом.";
  } finally {
    pendingIterationReview = false;
    send.disabled = false;
    messageInput.disabled = false;
    messageInput.focus();
  }
}

async function saveTypographyStudio() {
  const button = document.querySelector("#typography-studio-save");
  const status = document.querySelector("#typography-studio-status");
  button.disabled = true;
  const isNew = !currentTypographyArtifactId;
  try {
    const response = await fetch(isNew
      ? `/api/projects/${currentMoodboardProjectId}/artifacts`
      : `/api/projects/${currentMoodboardProjectId}/artifacts/${currentTypographyArtifactId}`, {
      method: isNew ? "POST" : "PUT",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ kind: "typography", payload: currentTypography }),
    });
    const result = await response.json();
    if (!response.ok || !result.success) throw new Error(result.error || "Не удалось сохранить типографику.");
    currentTypographyArtifactId = result.data.id;
    status.textContent = translateText("Типографика сохранена в проекте.");
  } catch (error) {
    status.textContent = error.message || translateText("Не удалось сохранить типографику.");
  } finally {
    button.disabled = false;
  }
}

function renderColorStudio() {
  const list = document.querySelector("#color-studio-list");
  list.replaceChildren();
  currentPalette.forEach((item, index) => {
    const row = createElement("article", "color-studio-row");
    const picker = document.createElement("input");
    picker.type = "color";
    picker.value = /^#[0-9a-f]{6}$/i.test(item.hex || "") ? item.hex : "#777777";
    picker.setAttribute("aria-label", translateText("Цвет"));
    picker.addEventListener("input", () => { item.hex = picker.value; });
    const name = document.createElement("input");
    name.type = "text";
    name.maxLength = 80;
    name.value = item.name || "";
    name.placeholder = translateText("Цвет без названия");
    name.addEventListener("input", () => { item.name = name.value; });
    const usage = document.createElement("input");
    usage.type = "text";
    usage.maxLength = 240;
    usage.value = item.usage || "";
    usage.placeholder = translateText("Применение цвета");
    usage.addEventListener("input", () => { item.usage = usage.value; });
    const remove = createElement("button", "color-studio-remove", "Удалить цвет");
    remove.type = "button";
    remove.addEventListener("click", () => { currentPalette.splice(index, 1); renderColorStudio(); });
    row.append(picker, name, usage, createElement("code", "color-studio-hex", item.hex || "#777777"), remove);
    picker.addEventListener("input", () => { row.querySelector(".color-studio-hex").textContent = picker.value; });
    list.append(row);
  });
  if (!currentPalette.length) list.append(createElement("p", "workspace-muted", "Нет цветов для палитры. Добавь цвет вручную."));
}

async function saveColorPalette() {
  const button = document.querySelector("#color-studio-save");
  const status = document.querySelector("#color-studio-status");
  button.disabled = true;
  const isNew = !currentPaletteArtifactId;
  const endpoint = isNew
    ? `/api/projects/${currentMoodboardProjectId}/artifacts`
    : `/api/projects/${currentMoodboardProjectId}/artifacts/${currentPaletteArtifactId}`;
  try {
    const response = await fetch(endpoint, {
      method: isNew ? "POST" : "PUT",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ kind: "palette", payload: { colors: currentPalette } }),
    });
    const result = await response.json();
    if (!response.ok || !result.success) throw new Error(result.error || "Не удалось сохранить палитру.");
    currentPaletteArtifactId = result.data.id;
    status.textContent = translateText("Палитра сохранена в проекте.");
  } catch (error) {
    status.textContent = error.message || translateText("Не удалось сохранить палитру.");
  } finally {
    button.disabled = false;
  }
}

function renderMoodboard() {
  const canvas = document.querySelector("#moodboard-canvas");
  canvas.replaceChildren();
  currentMoodboardItems.forEach((item, index) => {
    if (!item.id) item.id = `card-${crypto.randomUUID()}`;
    const card = createElement("article", `moodboard-card${item.type === "note" ? " moodboard-note" : ""}`);
    card.dataset.itemId = item.id;
    card.draggable = true;
    card.style.setProperty("--card-color", item.color || "#fff4e8");
    card.addEventListener("dragstart", (event) => {
      event.dataTransfer.setData("text/plain", String(index));
      event.dataTransfer.effectAllowed = "move";
    });
    card.addEventListener("dragover", (event) => { event.preventDefault(); });
    card.addEventListener("drop", (event) => {
      event.preventDefault();
      const sourceIndex = Number(event.dataTransfer.getData("text/plain"));
      if (!Number.isInteger(sourceIndex) || sourceIndex === index) return;
      const [moved] = currentMoodboardItems.splice(sourceIndex, 1);
      currentMoodboardItems.splice(index, 0, moved);
      renderMoodboard();
    });
    if (item.type === "reference") {
      const asset = currentMoodboardAssets.find((entry) => entry.id === item.asset_id);
      if (!asset) return;
      const image = document.createElement("img");
      image.src = `/api/projects/${currentMoodboardProjectId}/assets/${asset.id}?inline=1`;
      image.alt = asset.filename;
      card.append(image, createElement("p", "moodboard-filename", asset.filename));
    } else {
      const note = document.createElement("textarea");
      note.maxLength = 1000;
      note.value = item.text || "";
      note.placeholder = translateText("Запиши идею или наблюдение…");
      note.setAttribute("aria-label", translateText("Текст заметки"));
      note.addEventListener("input", () => { item.text = note.value; });
      card.append(note);
      const color = document.createElement("input");
      color.type = "color";
      color.value = /^#[0-9a-f]{6}$/i.test(item.color || "") ? item.color : "#fff4e8";
      color.setAttribute("aria-label", translateText("Цвет заметки"));
      color.addEventListener("input", () => { item.color = color.value; card.style.setProperty("--card-color", color.value); });
      card.append(color);
    }
    const remove = createElement("button", "moodboard-remove", "Убрать с доски");
    remove.type = "button";
    remove.addEventListener("click", () => {
      currentMoodboardItems.splice(index, 1);
      renderMoodboard();
    });
    card.append(remove);
    canvas.append(card);
  });
  if (!canvas.children.length) canvas.append(createElement("p", "workspace-muted", "Добавь референсы в проект или создай первую заметку."));
}

let currentMoodboardAssets = [];

async function saveMoodboard() {
  const saveButton = document.querySelector("#moodboard-save");
  const status = document.querySelector("#moodboard-status");
  saveButton.disabled = true;
  status.textContent = translateText("Сохраняем доску…");
  try {
    const isNew = !currentMoodboardArtifactId;
    const endpoint = isNew
      ? `/api/projects/${currentMoodboardProjectId}/artifacts`
      : `/api/projects/${currentMoodboardProjectId}/artifacts/${currentMoodboardArtifactId}`;
    const response = await fetch(endpoint, {
      method: isNew ? "POST" : "PUT",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ kind: "moodboard", payload: { items: currentMoodboardItems } }),
    });
    const result = await response.json();
    if (!response.ok || !result.success) throw new Error(result.error || "Не удалось сохранить доску.");
    currentMoodboardArtifactId = result.data.id;
    status.textContent = translateText("Доска сохранена в проекте.");
  } catch (error) {
    status.textContent = error.message || translateText("Не удалось сохранить доску.");
  } finally {
    saveButton.disabled = false;
  }
}

function setActiveNavigation(activeLink) {
  [navCreateLink, navHistoryLink, navProjectsLink, navSettingsLink].forEach((link) => {
    link.classList.toggle("active", link === activeLink);
  });
}

function showCreateView() {
  historySection.hidden = true;
  projectsSection.hidden = true;
  settingsSection.hidden = true;
  document.querySelector("#create-panel").hidden = false;
  setActiveNavigation(navCreateLink);
}

function showProjectsView() {
  historySection.hidden = true;
  settingsSection.hidden = true;
  document.querySelector("#create-panel").hidden = true;
  projectsSection.hidden = false;
  setActiveNavigation(navProjectsLink);
  loadProjects();
}

function showHistoryView() {
  document.querySelector("#create-panel").hidden = true;
  projectsSection.hidden = true;
  settingsSection.hidden = true;
  historySection.hidden = false;
  setActiveNavigation(navHistoryLink);
  loadHistory();
}

function showSettingsView() {
  historySection.hidden = true;
  projectsSection.hidden = true;
  document.querySelector("#create-panel").hidden = true;
  settingsSection.hidden = false;
  setActiveNavigation(navSettingsLink);
}

const themeSetting = document.querySelector("#setting-theme");
const languageSetting = document.querySelector("#setting-language");
const defaultModeSetting = document.querySelector("#setting-default-mode");
const saveHistorySetting = document.querySelector("#setting-save-history");
themeSetting.value = appSettings.theme;
languageSetting.value = appSettings.language;
defaultModeSetting.value = appSettings.defaultMode;
saveHistorySetting.checked = appSettings.saveHistory;

function announceSettingsSaved() {
  document.querySelector("#settings-save-note").textContent = translateText("Настройки сохранены в этом браузере.");
}

function translateStoredUi() {
  document.querySelectorAll("#history-list, #projects-list, #project-workspace, #results").forEach((container) => {
    const walker = document.createTreeWalker(container, NodeFilter.SHOW_TEXT);
    let node;
    while ((node = walker.nextNode())) node.nodeValue = translateText(node.nodeValue);
  });
  document.querySelectorAll("#history-list [aria-label], #projects-list [aria-label], #project-workspace [aria-label], #results [aria-label], #results [title]").forEach((element) => {
    ["aria-label", "title"].forEach((attribute) => {
      const value = element.getAttribute(attribute);
      if (value) element.setAttribute(attribute, translateText(value));
    });
  });
  document.querySelectorAll(".project-mode-tab").forEach((tab) => {
    tab.textContent = translateText(tab.textContent);
  });
}

themeSetting.addEventListener("change", () => {
  appSettings.theme = themeSetting.value;
  saveSettings();
  announceSettingsSaved();
});
languageSetting.addEventListener("change", () => {
  appSettings.language = languageSetting.value;
  saveSettings();
  translateStoredUi();
  updateCreationModeUI();
  renderSelectedFiles();
  renderObjectFiles();
  announceSettingsSaved();
});
defaultModeSetting.addEventListener("change", () => {
  appSettings.defaultMode = defaultModeSetting.value;
  activeCreationMode = appSettings.defaultMode;
  saveSettings();
  updateCreationModeUI();
  announceSettingsSaved();
});
saveHistorySetting.addEventListener("change", () => {
  appSettings.saveHistory = saveHistorySetting.checked;
  saveSettings();
  announceSettingsSaved();
});

function renderProjects() {
  const visible = savedProjects.filter((project) =>
    selectedProjectMode === "all" || project.mode === selectedProjectMode
  );
  projectsList.replaceChildren();
  projectsList.hidden = false;
  projectsSummary.hidden = true;
  projectsToolbar.hidden = false;
  projectsEmpty.hidden = visible.length > 0;
  projectsCount.textContent = appSettings.language === "en"
    ? `${visible.length} project${visible.length === 1 ? "" : "s"}`
    : `${visible.length} ${visible.length === 1 ? "проект" : "проектов"}`;
  projectsEmpty.hidden = visible.length > 0;
  document.querySelector("#projects-toolbar");

  visible.forEach((project) => {
    const card = createElement("article", "project-card");
    const top = createElement("div", "project-card-top");
    const badge = createElement("span", `project-badge is-${project.mode}`, project.mode === "quick" ? "QUICK MODE" : "PRO MODE");
    const date = new Date(project.updated_at).toLocaleDateString(appSettings.language === "en" ? "en-US" : "ru-RU", { day: "numeric", month: "short", year: "numeric" });
    top.append(badge, createElement("time", "project-date", date));
    card.append(top, createElement("h2", "", project.name));
    card.append(createElement("p", "project-description-preview", project.description || "Описание пока не добавлено."));
    const footer = createElement("div", "project-card-footer");
    footer.append(createElement("span", "", project.mode === "quick" ? "Пространство идей" : "Рабочее пространство"));
    card.append(footer);
    const open = createElement("button", "project-open-button", "Открыть проект ↗");
    open.type = "button";
    open.addEventListener("click", () => openProjectWorkspace(project.id));
    const remove = createElement("button", "project-delete-button", "Удалить проект");
    remove.type = "button";
    remove.addEventListener("click", async () => {
      if (!confirm(translateText("Удалить проект вместе со всеми файлами и материалами?"))) return;
      remove.disabled = true;
      try {
        const response = await fetch(`/api/projects/${project.id}`, { method: "DELETE" });
        const payload = await response.json();
        if (!response.ok || !payload.success) throw new Error(payload.error || "Не удалось удалить проект.");
        savedProjects = savedProjects.filter((item) => item.id !== project.id);
        renderProjects();
      } catch (error) {
        remove.disabled = false;
        setFeedback(error.message || "Не удалось удалить проект.");
      }
    });
    const actions = createElement("div", "project-card-actions");
    actions.append(open, remove);
    card.append(actions);
    projectsList.append(card);
  });
}

async function openProjectWorkspace(projectId) {
  try {
    const response = await fetch(`/api/projects/${projectId}`);
    const payload = await response.json();
    if (!response.ok || !payload.success) throw new Error(payload.error || "Не удалось открыть проект.");
    const { project, assets, artifacts } = payload.data;
    activeWorkspaceProjectId = projectId;
    currentMoodboardProjectId = projectId;
    currentMoodboardAssets = assets.filter((asset) => asset.kind === "reference");
    const moodboardArtifact = artifacts.find((artifact) => artifact.kind === "moodboard");
    currentMoodboardArtifactId = moodboardArtifact?.id || null;
    currentMoodboardItems = Array.isArray(moodboardArtifact?.payload?.items)
      ? moodboardArtifact.payload.items.filter((item) => item.type === "note" || currentMoodboardAssets.some((asset) => asset.id === item.asset_id))
      : currentMoodboardAssets.map((asset) => ({ type: "reference", asset_id: asset.id, color: "#fff4e8" }));
    const paletteArtifact = artifacts.find((artifact) => artifact.kind === "palette");
    const analysisArtifact = artifacts.find((artifact) => artifact.kind === "analysis");
    currentPaletteArtifactId = paletteArtifact?.id || null;
    currentPalette = Array.isArray(paletteArtifact?.payload?.colors)
      ? paletteArtifact.payload.colors
      : (analysisArtifact?.payload?.color_palette || []).map((item) => ({ name: item.color || "", hex: item.hex || "#777777", usage: item.usage || "" }));
    document.querySelector("#color-studio").hidden = project.mode !== "pro";
    document.querySelector("#contrast-checker").hidden = project.mode !== "pro";
    document.querySelector("#color-studio-status").textContent = "";
    renderColorStudio();
    const typographyArtifact = artifacts.find((artifact) => artifact.kind === "typography");
    const analysisTypography = analysisArtifact?.payload?.typography || {};
    currentTypographyArtifactId = typographyArtifact?.id || null;
    currentTypography = typographyArtifact?.payload || {
      style: analysisTypography.recommended_style || "",
      recommendations: analysisTypography.recommendations || "",
      roles: DEFAULT_TYPE_ROLES.map((role) => ({ ...role })),
    };
    document.querySelector("#typography-studio").hidden = project.mode !== "pro";
    document.querySelector("#typography-studio-status").textContent = "";
    renderTypographyStudio();
    const conversation = artifacts.find((artifact) => artifact.kind === "conversation");
    renderProjectChat(conversation?.payload?.messages || [], projectId);
    document.querySelector("#projects-summary-name").textContent = project.name;
    document.querySelector("#projects-summary-description").textContent = project.description || "Описание пока не добавлено.";
    document.querySelector("#project-promote-pro").hidden = project.mode !== "quick";
    document.querySelector("#project-chat-review").hidden = project.mode !== "quick";
    document.querySelector("#project-promote-status").textContent = "";
    const badge = document.querySelector("#projects-summary-mode");
    badge.className = `project-badge is-${project.mode}`;
    badge.textContent = project.mode === "quick" ? "QUICK MODE" : "PRO MODE";
    const assetList = document.querySelector("#workspace-assets");
    assetList.replaceChildren();
    const references = assets.filter((asset) => asset.kind === "reference");
    if (!references.length) assetList.append(createElement("p", "workspace-muted", "Референсов пока нет."));
    references.forEach((asset) => {
      const card = createElement("article", "reference-library-card");
      const preview = document.createElement("img");
      preview.src = `/api/projects/${projectId}/assets/${asset.id}?inline=1`;
      preview.alt = asset.filename;
      preview.loading = "lazy";
      const footer = createElement("div", "reference-library-footer");
      const download = createElement("a", "workspace-item", asset.filename);
      download.href = `/api/projects/${projectId}/assets/${asset.id}`;
      download.setAttribute("download", asset.filename);
      const remove = createElement("button", "reference-remove-button", "Удалить референс");
      remove.type = "button";
      remove.addEventListener("click", async () => {
        if (!confirm(`${translateText("Удалить референс")}: ${asset.filename}?`)) return;
        remove.disabled = true;
        try {
          const deletion = await fetch(`/api/projects/${projectId}/assets/${asset.id}`, { method: "DELETE" });
          const result = await deletion.json();
          if (!deletion.ok || !result.success) throw new Error(result.error || "Не удалось удалить референс.");
          card.remove();
          if (!assetList.querySelector(".reference-library-card")) assetList.append(createElement("p", "workspace-muted", "Референсов пока нет."));
        } catch (error) {
          remove.disabled = false;
          setFeedback(error.message || "Не удалось удалить референс.");
        }
      });
      footer.append(download, remove);
      card.append(preview, footer);
      assetList.append(card);
    });
    const artifactList = document.querySelector("#workspace-artifacts");
    artifactList.replaceChildren();
    const latestQuickDirectionId = [...artifacts].reverse().find((artifact) => artifact.kind === "quick_direction")?.id;
    if (!artifacts.length) artifactList.append(createElement("p", "workspace-muted", "Анализ и бриф появятся после работы над проектом."));
    artifacts.forEach((artifact) => {
      const card = createElement("article", "workspace-artifact");
      const title = { analysis: "Анализ", brief: "Дизайн-бриф", quick_direction: "Quick-направление", moodboard: "Moodboard", palette: "Цветовая палитра", typography: "Типографика", reference_link: "Источник референса" }[artifact.kind] || artifact.kind;
      card.append(createElement("strong", "", title));
      if (artifact.kind === "quick_direction" && artifact.id === latestQuickDirectionId) {
        card.append(createElement("span", "quick-saved-current", translateText("Последний выбранный вариант")));
      }
      if (artifact.kind === "reference_link" && /^https?:\/\//i.test(artifact.payload?.url || "")) {
        const source = createElement("a", "workspace-source-link", artifact.payload.host || artifact.payload.url);
        source.href = artifact.payload.url;
        source.target = "_blank";
        source.rel = "noopener noreferrer";
        card.append(source);
        artifactList.append(card);
        return;
      }
      const summary = artifact.kind === "quick_direction"
        ? `${artifact.payload?.direction?.title || "Направление"} · ${artifact.payload?.direction?.concept || "Сохранённый вариант"}`
        : (artifact.payload?.summary || artifact.payload?.concept || "Материал сохранён.");
      card.append(createElement("p", "", summary));
      if (artifact.kind === "quick_direction" && artifact.payload?.direction) {
        const savedDirection = artifact.payload.direction;
        const continueSaved = createElement("button", "workspace-view-button", translateText("Продолжить с этим вариантом"));
        continueSaved.type = "button";
        continueSaved.addEventListener("click", async () => {
          const directionChanges = Array.isArray(savedDirection.changes) ? savedDirection.changes : [];
          const requestText = `${translateText("Продолжи работу с направлением")}: ${savedDirection.title || ""}\n${savedDirection.concept || ""}\n${directionChanges.map((change) => `• ${change.area}: ${change.action} (${change.reason})`).join("\n")}\n${translateText("Сохрани ограничения и не начинай анализ заново.")}`;
          await openProjectWorkspace(projectId);
          const chatInput = document.querySelector("#project-chat-message");
          chatInput.value = requestText;
          chatInput.focus();
          chatInput.scrollIntoView({ behavior: "smooth", block: "center" });
        });
        card.append(continueSaved);
      }
      if (artifact.kind === "analysis" && artifact.payload && typeof artifact.payload === "object") {
        const viewAnalysis = createElement("button", "workspace-view-button", "Посмотреть результаты анализа");
        viewAnalysis.type = "button";
        viewAnalysis.addEventListener("click", () => {
          activeProjectId = projectId;
          latestAnalysis = artifact.payload;
          activeCreationMode = project.mode;
          creationModeCards.forEach((modeCard) => {
            const active = modeCard.dataset.mode === activeCreationMode;
            modeCard.classList.toggle("is-selected", active);
            modeCard.setAttribute("aria-pressed", String(active));
          });
          updateCreationModeUI();
          showCreateView();
          renderAnalysis(latestAnalysis);
          setFeedback("Загружен сохранённый результат анализа проекта.", false);
        });
        card.append(viewAnalysis);
      }
      artifactList.append(card);
    });
    projectsList.hidden = true;
    projectsEmpty.hidden = true;
    projectsToolbar.hidden = true;
    projectsSummary.hidden = false;
  } catch (error) {
    setFeedback(error.message || "Не удалось открыть проект.");
  }
}

async function promoteQuickProjectToPro() {
  if (!activeWorkspaceProjectId) return;
  const button = document.querySelector("#project-promote-pro");
  const status = document.querySelector("#project-promote-status");
  button.disabled = true;
  status.textContent = translateText("Переводим Quick-проект в Pro…");
  try {
    const response = await fetch(`/api/projects/${activeWorkspaceProjectId}`, {
      method: "PATCH",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ mode: "pro" }),
    });
    const payload = await response.json();
    if (!response.ok || !payload.success) throw new Error(payload.error || "Не удалось открыть проект в Pro.");
    activeProjectId = activeWorkspaceProjectId;
    await openProjectWorkspace(activeWorkspaceProjectId);
    status.textContent = translateText("Проект открыт в Pro. Все фото, анализы и материалы сохранены.");
    savedProjects = savedProjects.map((project) => project.id === activeWorkspaceProjectId ? payload.data : project);
  } catch (error) {
    status.textContent = error.message || "Не удалось открыть проект в Pro.";
  } finally {
    button.disabled = false;
  }
}

async function loadProjects() {
  projectsList.replaceChildren(createElement("p", "projects-loading", "Загружаем проекты…"));
  try {
    const response = await fetch("/api/projects");
    const payload = await response.json();
    if (!response.ok || !payload.success) throw new Error(payload.error || "Не удалось загрузить проекты.");
    savedProjects = payload.data || [];
    renderProjects();
  } catch (error) {
    projectsList.replaceChildren(createElement("p", "projects-load-error", error.message || "Не удалось загрузить проекты."));
  }
}

function openProjectDialog() {
  projectForm.reset();
  projectFormError.textContent = "";
  projectDialog.showModal();
  document.querySelector("#new-project-name").focus();
}

async function createProject(event) {
  event.preventDefault();
  const formData = new FormData(projectForm);
  const submit = projectForm.querySelector('button[type="submit"]');
  submit.disabled = true;
  projectFormError.textContent = "";
  try {
    const response = await fetch("/api/projects", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        name: formData.get("name"),
        description: formData.get("description"),
        mode: formData.get("mode"),
      }),
    });
    const payload = await response.json();
    if (!response.ok || !payload.success) throw new Error(payload.error || "Не удалось создать проект.");
    projectDialog.close();
    selectedProjectMode = "all";
    document.querySelectorAll(".project-mode-tab").forEach((tab) => {
      const active = tab.dataset.mode === "all";
      tab.classList.toggle("active", active);
      tab.setAttribute("aria-pressed", String(active));
    });
    await loadProjects();
    setFeedback("Проект создан.", false);
  } catch (error) {
    projectFormError.textContent = error.message || "Не удалось создать проект.";
  } finally {
    submit.disabled = false;
  }
}

navProjectsLink.addEventListener("click", (event) => { event.preventDefault(); showProjectsView(); });
navSettingsLink.addEventListener("click", (event) => { event.preventDefault(); showSettingsView(); });
document.querySelector("#projects-back-button").addEventListener("click", renderProjects);
async function updateContrastCheck() {
  const foreground = document.querySelector("#contrast-foreground").value;
  const background = document.querySelector("#contrast-background").value;
  const result = document.querySelector("#contrast-result");
  try {
    const response = await fetch("/api/projects/checks/contrast", {
      method: "POST", headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ foreground, background }),
    });
    const payload = await response.json();
    if (!response.ok || !payload.success) throw new Error(payload.error || "Проверка недоступна.");
    const data = payload.data;
    result.textContent = data.status === "insufficient_data" ? data.message : `${data.ratio}:1 · ${data.message}`;
    result.dataset.status = data.status;
  } catch (error) {
    result.textContent = error.message || "Проверка недоступна.";
    result.dataset.status = "error";
  }
}
document.querySelector("#contrast-foreground").addEventListener("input", updateContrastCheck);
document.querySelector("#contrast-background").addEventListener("input", updateContrastCheck);
document.querySelector("#color-studio-add").addEventListener("click", () => {
  if (currentPalette.length >= 24) return;
  currentPalette.push({ name: "", hex: "#777777", usage: "" });
  renderColorStudio();
});
document.querySelector("#color-studio-save").addEventListener("click", saveColorPalette);
document.querySelector("#typography-studio-save").addEventListener("click", saveTypographyStudio);
document.querySelector("#project-chat-form").addEventListener("submit", submitProjectChat);
document.querySelector("#project-chat-review").addEventListener("click", () => {
  const messageInput = document.querySelector("#project-chat-message");
  const status = document.querySelector("#project-chat-status");
  if (!document.querySelector("#project-chat-image").files[0]) {
    status.textContent = translateText("Добавь обновлённое фото, чтобы сравнить его с исходником.");
    return;
  }
  if (!messageInput.value.trim()) messageInput.value = translateText("Сравни обновлённый вариант с исходником и выбранным направлением.");
  pendingIterationReview = true;
  document.querySelector("#project-chat-form").requestSubmit();
});
document.querySelector("#project-promote-pro").addEventListener("click", promoteQuickProjectToPro);
document.querySelector("#project-chat-image").addEventListener("change", (event) => {
  document.querySelector("#project-chat-file-name").textContent = event.target.files[0]?.name || "";
});
document.querySelector("#new-project-button").addEventListener("click", openProjectDialog);
document.querySelector("#empty-new-project-button").addEventListener("click", openProjectDialog);
document.querySelector("#close-project-dialog").addEventListener("click", () => projectDialog.close());
document.querySelector("#cancel-project-dialog").addEventListener("click", () => projectDialog.close());
projectForm.addEventListener("submit", createProject);
document.querySelectorAll(".project-mode-tab").forEach((tab) => {
  tab.addEventListener("click", () => {
    selectedProjectMode = tab.dataset.mode;
    document.querySelectorAll(".project-mode-tab").forEach((item) => {
      const active = item === tab;
      item.classList.toggle("active", active);
      item.setAttribute("aria-pressed", String(active));
    });
    renderProjects();
  });
});

async function loadHistory() {
  try {
    const response = await fetch("/api/history");
    const payload = await response.json();

    if (!response.ok || !payload.success) {
      throw new Error(payload.error || "Не удалось загрузить историю.");
    }

    historyEntries = payload.data || [];
    renderHistory();
  } catch (error) {
    setFeedback(error.message || "Не удалось загрузить историю.");
  }
}

function renderHistory() {
  historyList.replaceChildren();

  if (!historyEntries || historyEntries.length === 0) {
    historyEmpty.hidden = false;
    return;
  }

  historyEmpty.hidden = true;

  historyEntries.forEach((entry) => {
    const card = document.createElement("article");
    card.className = "history-card";

    const date = new Date(entry.created_at).toLocaleString(appSettings.language === "en" ? "en-US" : "ru-RU", {
      day: "2-digit",
      month: "2-digit",
      year: "numeric",
      hour: "2-digit",
      minute: "2-digit",
    });

    const info = document.createElement("div");
    info.className = "history-info";

    const title = document.createElement("h3");
    title.textContent = entry.description || "Без описания";

    const meta = document.createElement("p");
    meta.className = "history-meta";
    meta.textContent = appSettings.language === "en"
      ? `${date} · ${entry.image_count} reference(s)`
      : `${date} · ${entry.image_count} референс(ов)`;

    const preview = document.createElement("p");
    preview.className = "history-preview";
    preview.textContent = entry.summary || entry.concept || "Нет данных";

    const actions = document.createElement("div");
    actions.className = "history-actions";

    const restoreBtn = document.createElement("button");
    restoreBtn.type = "button";
    restoreBtn.className = "history-button";
    restoreBtn.textContent = translateText("Восстановить");
    restoreBtn.setAttribute("aria-label", `${translateText("Восстановить генерацию от")} ${date}`);
    restoreBtn.addEventListener("click", () => restoreFromHistory(entry.id));

    const deleteBtn = document.createElement("button");
    deleteBtn.type = "button";
    deleteBtn.className = "history-button history-button-delete";
    deleteBtn.textContent = translateText("Удалить");
    deleteBtn.setAttribute("aria-label", `${translateText("Удалить запись от")} ${date}`);
    deleteBtn.addEventListener("click", () => deleteFromHistory(entry.id));

    actions.append(restoreBtn, deleteBtn);
    info.append(title, meta, preview);
    card.append(info, actions);
    historyList.append(card);
  });
}

async function saveToHistory(analysis, selectedFeatures, briefData) {
  const entryData = {
    description: descriptionInput.value.trim(),
    analysis: analysis || {},
    selected_features: selectedFeatures || [],
    brief: briefData || {},
  };

  try {
    const response = await fetch("/api/history", {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
      },
      body: JSON.stringify(entryData),
    });

    const payload = await response.json();

    if (!response.ok || !payload.success) {
      throw new Error(payload.error || "Не удалось сохранить в историю.");
    }

    const entryId = payload.data && payload.data.id ? payload.data.id : null;

    const localEntry = {
      id: entryId || `local-${Date.now()}`,
      created_at: new Date().toISOString(),
      description: entryData.description,
      summary: entryData.analysis && entryData.analysis.summary ? entryData.analysis.summary : "",
      image_count: Array.isArray(entryData.analysis && entryData.analysis.images_analysis)
        ? entryData.analysis.images_analysis.length
        : 0,
      analysis: entryData.analysis,
      selected_features: entryData.selected_features,
      brief: entryData.brief,
    };

    historyEntries.unshift(localEntry);
    renderHistory();

    setFeedback("Запись сохранена в историю генераций.", false);
  } catch (error) {
    setFeedback(
      error.message || "Не удалось сохранить запись в историю.",
      true
    );
  }
}

async function restoreFromHistory(entryId) {
  activeProjectId = null;
  // Сначала получаем полную запись с сервера (включая analysis, selected_features, brief)
  try {
    const response = await fetch(`/api/history/${entryId}`);
    const payload = await response.json();

    if (!response.ok || !payload.success) {
      throw new Error(payload.error || "Не удалось получить запись из истории.");
    }

    const entry = payload.data;

    showCreateView();

    // Восстанавливаем описание проекта
    if (entry.description) {
      descriptionInput.value = entry.description;
    }

    // Восстанавливаем полный анализ и результаты анализа изображений
    const analysis = entry.analysis || {};
    if (analysis.summary || analysis.images_analysis) {
      latestAnalysis = analysis;
      renderAnalysis(analysis);
    }

    // Восстанавливаем выбранные характеристики и формируем бриф
    const selectedFeatures = entry.selected_features || [];
    const briefData = entry.brief || {};

    if (selectedFeatures.length && Object.keys(briefData).length) {
      // Даем время на отрисовку анализа, затем формируем бриф с сохранёнными характеристиками
      await new Promise(resolve => setTimeout(resolve, 100));

      const checkboxList = document.querySelector(".characteristics-list");
      const briefButton = document.querySelector(".brief-button");

      if (checkboxList && briefButton) {
        // Помечаем сохранённые характеристики
        const checkboxes = checkboxList.querySelectorAll("input[type='checkbox']");
        checkboxes.forEach((checkbox) => {
          if (selectedFeatures.includes(checkbox.value)) {
            checkbox.checked = true;
          }
        });

        // Формируем бриф с сохранёнными характеристиками
        await renderBrief(latestAnalysis, checkboxList, briefButton, briefData);

        // Восстанавливаем отредактированные значения полей брифа из сохранённого briefData
        const briefCard = document.querySelector(".brief-card");
        if (briefCard) {
          const fieldLabels = briefCard.querySelectorAll(".brief-field-label");
          const editors = briefCard.querySelectorAll("textarea.brief-editor");

          fieldLabels.forEach((label, index) => {
            const editor = editors[index];
            if (!editor) return;
            const labelText = label.textContent || "";

            if (labelText.includes("Визуальное направление")) {
              editor.value = briefData.concept || briefData.visual_direction || "";
            } else if (labelText.includes("Цветовая палитра")) {
              if (Array.isArray(briefData.color_palette)) {
                editor.value = briefData.color_palette
                  .map((item) => `${item.color || "Цвет"} ${item.hex || ""} — ${item.usage || ""}`)
                  .join("\n");
              }
            } else if (labelText.includes("Композиция")) {
              editor.value = briefData.composition || "";
            } else if (labelText.includes("Стиль и настроение")) {
              editor.value = [briefData.typography, briefData.mood].filter(Boolean).join("\n\n") || "";
            } else if (labelText.includes("Рекомендуемые визуальные приёмы")) {
              const items = [
                ...(Array.isArray(briefData.key_elements) ? briefData.key_elements : []),
                ...(Array.isArray(briefData.final_recommendations) ? briefData.final_recommendations : []),
              ];
              editor.value = items.map((item) => `• ${item}`).join("\n") || "";
            }
          });
        }
      }
    }

    setFeedback("Генерация восстановлена из истории.");
  } catch (error) {
    setFeedback(error.message || "Не удалось восстановить запись из истории.");
  }
}

async function deleteFromHistory(entryId) {
  if (!confirm("Удалить эту запись из истории?")) {
    return;
  }

  try {
    const response = await fetch(`/api/history/${entryId}`, {
      method: "DELETE",
    });

    const payload = await response.json();

    if (!response.ok || !payload.success) {
      throw new Error(payload.error || "Не удалось удалить запись.");
    }

    historyEntries = historyEntries.filter((item) => item.id !== entryId);
    renderHistory();
    setFeedback("Запись удалена.");
  } catch (error) {
    setFeedback(error.message || "Не удалось удалить запись.");
  }
}

async function clearHistory() {
  if (!confirm("Очистить всю историю генераций?")) {
    return;
  }

  const ids = historyEntries.map((item) => item.id);
  for (const id of ids) {
    try {
      await fetch(`/api/history/${id}`, { method: "DELETE" });
    } catch (error) {
      console.warn(`Не удалось удалить запись ${id}:`, error);
    }
  }

  historyEntries = [];
  renderHistory();
  setFeedback("История очищена.");
}

// Навигация по сайдбару
navHistoryLink.addEventListener("click", (event) => {
  event.preventDefault();
  if (projectsSection) projectsSection.hidden = true;
  showHistoryView();
});

navCreateLink.addEventListener("click", (event) => {
  event.preventDefault();
  activeProjectId = null;
  latestAnalysis = null;
  if (projectsSection) projectsSection.hidden = true;
  showCreateView();
});

historyClearButton.addEventListener("click", clearHistory);

// Сохранение в историю после успешного формирования брифа
const originalRenderBrief = renderBrief;
renderBrief = async function (data, checkboxList, briefButton, savedBriefData = null) {
  await originalRenderBrief(data, checkboxList, briefButton, savedBriefData);

  // Восстановление не является новой генерацией и не должно создавать запись истории.
  if (savedBriefData) return;
  if (!appSettings.saveHistory) {
    setFeedback("Бриф создан. Сохранение в историю отключено в настройках.", false);
    return;
  }

  const selected = Array.from(
    checkboxList.querySelectorAll("input:checked")
  ).map((input) => input.value);

  const briefCard = document.querySelector(".brief-card");
  if (briefCard && selected.length) {
    const editors = briefCard.querySelectorAll("textarea.brief-editor");
    const briefData = {
      concept: "",
      visual_direction: "",
      target_audience: "",
      color_palette: [],
      typography: "",
      composition: "",
      mood: "",
      key_elements: [],
      final_recommendations: [],
    };

    const fieldLabels = briefCard.querySelectorAll(".brief-field-label");
    fieldLabels.forEach((label, index) => {
      const editor = document.getElementById(`brief-${index + 1}`);
      if (!editor) return;
      const labelText = label.textContent || "";
      if (labelText.includes("Визуальное направление")) {
        briefData.concept = editor.value;
        briefData.visual_direction = editor.value;
      } else if (labelText.includes("Цветовая палитра")) {
        briefData.color_palette = editor.value
          .split("\n")
          .filter(Boolean)
          .map((line) => {
            const match = line.match(/#([0-9a-fA-F]{6})/);
            return {
              color: line.split(" ")[0] || "Цвет",
              hex: match ? `#${match[1]}` : "",
              usage: line,
            };
          });
      } else if (labelText.includes("Композиция")) {
        briefData.composition = editor.value;
      } else if (labelText.includes("Стиль и настроение")) {
        briefData.typography = editor.value;
        briefData.mood = editor.value;
      } else if (labelText.includes("Рекомендуемые визуальные приёмы")) {
        const items = editor.value
          .split("\n")
          .map((line) => line.replace(/^•\s*/, ""))
          .filter(Boolean);
        briefData.key_elements = items;
        briefData.final_recommendations = items;
      }
    });

    await saveToHistory(data, selected, briefData);
  }
};
