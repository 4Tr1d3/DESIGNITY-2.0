import React, { useEffect, useRef } from "react";
import { createRoot } from "react-dom/client";
import {
  Excalidraw,
  MainMenu,
  convertToExcalidrawElements,
  exportToBlob,
  exportToSvg,
} from "@excalidraw/excalidraw";
import "@excalidraw/excalidraw/index.css";
import "./board-editor.css";

const empty = {
  elements: [],
  appState: {
    viewBackgroundColor: "#171615",
    theme: "dark",
    gridSize: 20,
    currentItemRoughness: 0,
  },
  files: {},
};
let root;
let apiRef;
let initialState = empty;
let onSceneChange = () => {};
let lastChangeTimer;

function Editor() {
  const ready = useRef(false);
  useEffect(() => {
    const hideForeignControls = () => {
      document.querySelectorAll("button, a, [role='button'], label.sidebar-trigger__label-element").forEach((element) => {
        if (element.classList.contains("designity-hidden-control")) return;
        const sidebarInput = element.querySelector("input[aria-label], input[title]");
        const metadata = [
          element.getAttribute("aria-label"),
          element.getAttribute("title"),
          element.getAttribute("data-testid"),
          typeof element.className === "string" ? element.className : "",
          sidebarInput?.getAttribute("aria-label"),
          sidebarInput?.getAttribute("title"),
        ].filter(Boolean).join(" ");
        const buttonText = element.textContent.replace(/\s+/g, " ").trim().toLowerCase();
        if (
          /(library|библиотек|help|справк|горяч)/i.test(metadata) ||
          ["library", "библиотека", "help", "справка", "?"].includes(buttonText)
        ) {
          element.classList.add("designity-hidden-control");
          element.style.setProperty("display", "none", "important");
          element.setAttribute("hidden", "");
          element.setAttribute("aria-hidden", "true");
          element.tabIndex = -1;
        }
      });
    };
    hideForeignControls();
    const observer = new MutationObserver(hideForeignControls);
    observer.observe(document.body, { childList: true, subtree: true });
    return () => observer.disconnect();
  }, []);
  return (
    <Excalidraw
      initialData={initialState}
      theme="dark"
      langCode="ru-RU"
      validateEmbeddable={false}
      onLinkOpen={(_element, event) => {
        event.nativeEvent.preventDefault();
        event.nativeEvent.stopPropagation();
      }}
      excalidrawAPI={(api) => {
        apiRef = api;
        window.designityBoardEditor = {
          load(data) {
            initialState = data || empty;
            api.addFiles(Object.values(initialState.files || {}));
            api.updateScene({
              elements: (initialState.elements || []).map((element) =>
                ["rectangle", "ellipse", "diamond", "line", "arrow"].includes(
                  element.type,
                )
                  ? { ...element, roughness: 0 }
                  : element,
              ),
              appState: { ...initialState.appState, currentItemRoughness: 0 },
            });
          },
          setColor(hex) {
            const color = /^#[\da-f]{6}$/i.test(hex || "") ? hex : "#f0865f";
            const state = api.getAppState();
            const selectedIds = new Set(
              Object.entries(state.selectedElementIds || {})
                .filter(([, selected]) => selected)
                .map(([id]) => id),
            );
            const now = Date.now();
            api.updateScene({
              elements: api.getSceneElements().map((element) =>
                selectedIds.has(element.id) && element.type !== "image"
                  ? {
                      ...element,
                      strokeColor: color,
                      ...(["line", "arrow", "freedraw"].includes(element.type)
                        ? {}
                        : { backgroundColor: color }),
                      roughness: 0,
                      version: (element.version || 0) + 1,
                      versionNonce: Math.floor(Math.random() * 2 ** 31),
                      updated: now,
                    }
                  : element,
              ),
              appState: {
                currentItemStrokeColor: color,
                currentItemBackgroundColor: color,
                currentItemRoughness: 0,
              },
            });
          },
          async exportPng(filename) {
            const blob = await exportToBlob({
              elements: api.getSceneElements(),
              appState: { ...api.getAppState(), exportBackground: true },
              files: api.getFiles(),
              mimeType: "image/png",
              exportPadding: 32,
            });
            const url = URL.createObjectURL(blob);
            const anchor = document.createElement("a");
            anchor.href = url;
            anchor.download = `${filename || "designity-board"}.png`;
            anchor.click();
            setTimeout(() => URL.revokeObjectURL(url), 1000);
          },
          async exportSvg(filename) {
            const svg = await exportToSvg({
              elements: api.getSceneElements(),
              appState: api.getAppState(),
              files: api.getFiles(),
              exportPadding: 32,
            });
            const blob = new Blob([new XMLSerializer().serializeToString(svg)], {
              type: "image/svg+xml;charset=utf-8",
            });
            const url = URL.createObjectURL(blob);
            const anchor = document.createElement("a");
            anchor.href = url;
            anchor.download = `${filename || "designity-board"}.svg`;
            anchor.click();
            setTimeout(() => URL.revokeObjectURL(url), 1000);
          },
          scenePoint(clientX, clientY) {
            const state = api.getAppState();
            return {
              x:
                (clientX - state.offsetLeft) / state.zoom.value - state.scrollX,
              y: (clientY - state.offsetTop) / state.zoom.value - state.scrollY,
            };
          },
          async addImage(url, point) {
            const response = await fetch(url);
            if (!response.ok)
              throw new Error("Не удалось загрузить фото из материалов.");
            const blob = await response.blob();
            const bitmap = await createImageBitmap(blob);
            const scale = Math.min(1, 420 / bitmap.width, 320 / bitmap.height);
            const width = Math.max(1, Math.round(bitmap.width * scale));
            const height = Math.max(1, Math.round(bitmap.height * scale));
            bitmap.close();
            const dataURL = await new Promise((resolve, reject) => {
              const reader = new FileReader();
              reader.onload = () => resolve(reader.result);
              reader.onerror = reject;
              reader.readAsDataURL(blob);
            });
            const fileId = crypto.randomUUID();
            const state = api.getAppState();
            const center = point || {
              x: -state.scrollX + state.width / (2 * state.zoom.value),
              y: -state.scrollY + state.height / (2 * state.zoom.value),
            };
            api.addFiles([
              {
                id: fileId,
                mimeType: blob.type || "image/png",
                dataURL,
                created: Date.now(),
              },
            ]);
            const image = convertToExcalidrawElements([
              {
                type: "image",
                x: center.x - width / 2,
                y: center.y - height / 2,
                width,
                height,
                fileId,
              },
            ]);
            api.updateScene({
              elements: [...api.getSceneElements(), ...image],
            });
          },
          getData() {
            return {
              elements: api.getSceneElementsIncludingDeleted(),
              appState: {
                viewBackgroundColor: api.getAppState().viewBackgroundColor,
                gridSize: api.getAppState().gridSize,
                theme: api.getAppState().theme,
              },
              files: api.getFiles(),
            };
          },
          getLayers() {
            const selectedIds = api.getAppState().selectedElementIds || {};
            return api.getSceneElements().slice().reverse().map((element) => ({
              id: element.id,
              type: element.type,
              text: element.text || "",
              fileId: element.fileId || "",
              color: element.backgroundColor || element.strokeColor || "",
              selected: Boolean(selectedIds[element.id]),
            }));
          },
          selectLayer(id) {
            const element = api.getSceneElements().find((item) => item.id === id);
            if (!element) return;
            api.updateScene({ appState: { selectedElementIds: { [id]: true } } });
            api.scrollToContent(element, { fitToContent: false, animate: true });
          },
          moveLayer(id, direction) {
            const elements = api.getSceneElements().slice();
            const index = elements.findIndex((element) => element.id === id);
            const target = index + direction;
            if (index < 0 || target < 0 || target >= elements.length) return;
            [elements[index], elements[target]] = [elements[target], elements[index]];
            api.updateScene({ elements });
          },
          addNote(text) {
            const elements = api.getSceneElements();
            const state = api.getAppState();
            const x =
              -state.scrollX +
              state.width / (2 * state.zoom.value) -
              150 +
              (elements.length % 6) * 24;
            const y =
              -state.scrollY +
              state.height / (2 * state.zoom.value) -
              70 +
              (elements.length % 5) * 24;
            const fill = "#f4d36a";
            const textColor = "#24211f";
            const groupId = crypto.randomUUID();
            api.updateScene({
              elements: [
                ...elements,
                ...convertToExcalidrawElements([
                  {
                    type: "rectangle",
                    x,
                    y,
                    width: 280,
                    height: 140,
                    backgroundColor: fill,
                    strokeColor: fill,
                    roughness: 0,
                    roundness: { type: 3 },
                    groupIds: [groupId],
                  },
                  {
                    type: "text",
                    x: x + 14,
                    y: y + 14,
                    text,
                    fontSize: 20,
                    strokeColor: textColor,
                    groupIds: [groupId],
                  },
                ]),
              ],
            });
          },
          addAIObjects(actions) {
            const existing = api.getSceneElements();
            const appState = api.getAppState();
            const centerX = -appState.scrollX + appState.width / (2 * appState.zoom.value);
            const centerY = -appState.scrollY + appState.height / (2 * appState.zoom.value);
            const validActions = (Array.isArray(actions) ? actions : []).slice(0, 8);
            const objects = validActions.flatMap((action, index) => {
              const type = ["note", "text", "circle", "rectangle", "line", "arrow"].includes(action.type)
                ? action.type
                : "text";
              const text = String(action.text || "").slice(0, 500);
              const fill = /^#[\da-f]{6}$/i.test(action.fill || "") ? action.fill : "#f5eee6";
              const contrastText = Number.parseInt(fill.slice(1, 3), 16) * 0.299 + Number.parseInt(fill.slice(3, 5), 16) * 0.587 + Number.parseInt(fill.slice(5, 7), 16) * 0.114 < 145 ? "#ffffff" : "#24211f";
              const x = centerX + (Number.isFinite(action.x) ? Math.max(-500, Math.min(500, action.x)) : -360 + (index % 3) * 250);
              const y = centerY + (Number.isFinite(action.y) ? Math.max(-500, Math.min(500, action.y)) : -100 + Math.floor(index / 3) * 170);
              const width = Number.isFinite(action.width) ? Math.max(60, Math.min(600, action.width)) : 240;
              const height = Number.isFinite(action.height) ? Math.max(60, Math.min(600, action.height)) : 140;
              if (type === "circle") return [{ type: "ellipse", x, y, width, height, backgroundColor: fill, strokeColor: fill, roughness: 0 }];
              if (type === "note") return [
                { type: "rectangle", x, y, width, height, backgroundColor: fill, strokeColor: fill, roughness: 0, roundness: { type: 3 } },
                { type: "text", x: x + 14, y: y + 14, text: text || "Заметка", fontSize: 20, strokeColor: contrastText },
              ];
              if (type === "rectangle") return [{ type: "rectangle", x, y, width, height, backgroundColor: fill, strokeColor: fill, roughness: 0, roundness: { type: 3 } }];
              if (type === "line" || type === "arrow") return [{ type, x, y, width, height, strokeColor: fill, roughness: 0, endArrowhead: type === "arrow" ? "arrow" : null }];
              return [{ type: "text", x, y, text: text || "Текст", fontSize: Math.min(48, Math.max(16, Math.round(height / 5))), strokeColor: fill }];
            });
            const converted = convertToExcalidrawElements(objects);
            api.updateScene({ elements: [...existing, ...converted] });
          },
        };
        ready.current = true;
      }}
      onChange={(elements, appState, files) => {
        if (!ready.current) return;
        clearTimeout(lastChangeTimer);
        lastChangeTimer = setTimeout(() => {
          onSceneChange({
              elements,
              appState: {
                viewBackgroundColor: appState.viewBackgroundColor,
                gridSize: appState.gridSize,
                theme: appState.theme,
              },
              files,
          });
        }, 800);
      }}
      UIOptions={{
        canvasActions: {
          loadScene: false,
          saveToActiveFile: false,
          export: { saveFileToDisk: true },
          toggleTheme: true,
        },
      }}
    >
      <MainMenu>
        <MainMenu.DefaultItems.Export />
        <MainMenu.DefaultItems.ChangeCanvasBackground />
        <MainMenu.DefaultItems.ClearCanvas />
      </MainMenu>
    </Excalidraw>
  );
}

window.designityMountEditor = (callback) => {
  onSceneChange = callback;
  root ||= createRoot(document.getElementById("designity-editor-root"));
  root.render(<Editor />);
};

window.dispatchEvent(new Event("designity-excalidraw-ready"));
