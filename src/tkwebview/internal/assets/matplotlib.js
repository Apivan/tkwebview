/// <reference path="./typedef.d.ts" />

const vertexShaderSource = `
  attribute vec2 a_position;
  attribute vec2 a_texCoord;
  varying vec2 v_texCoord;
  void main() {
    gl_Position = vec4(a_position, 0.0, 1.0);
    v_texCoord = a_texCoord;
  }
`;

const fragmentShaderSource = `
  precision mediump float;
  varying vec2 v_texCoord;
  uniform sampler2D u_texture;
  void main() {
    gl_FragColor = texture2D(u_texture, v_texCoord);
  }
`;

/** @type {WeakMap<HTMLCanvasElement, PlotState>} */
const matplotlibStates = new WeakMap();
/** @type {WeakMap<HTMLCanvasElement, HTMLDivElement>} */
const matplotlibRubberbands = new WeakMap();

/**
 * Find a plot backing canvas from either a host or a direct surface.
 * @param {WidgetElement | HTMLCanvasElement | null} element
 * @returns {HTMLCanvasElement | null}
 */
const resolveMatplotlibCanvas = (element) => {
  if (!element) {
    return null;
  }
  if (element instanceof HTMLCanvasElement) {
    return element;
  }
  if (element.tkvMatplotlibCanvas instanceof HTMLCanvasElement) {
    return element.tkvMatplotlibCanvas;
  }
  if (element.tkvCanvasElement instanceof HTMLCanvasElement) {
    return element.tkvCanvasElement;
  }
  if (typeof element.querySelector === "function") {
    const canvas = element.querySelector("canvas");
    if (canvas instanceof HTMLCanvasElement) {
      return canvas;
    }
  }
  return null;
};

/**
 * Notify Python of finite CSS plot dimensions after host resizing.
 * @param {WidgetElement} container
 * @param {number} width
 * @param {number} height
 * @returns {void}
 */
const emitMatplotlibContainerSize = (container, width, height) => {
  if (!container || !container.dataset) {
    return;
  }
  const widgetId = container.dataset.widgetId;
  if (!widgetId || typeof window.tkvSendEvent !== "function") {
    return;
  }
  if (!Number.isFinite(width) || !Number.isFinite(height)) {
    return;
  }
  window.tkvSendEvent(widgetId, "matplotlib-container-size", { width, height });
};

/**
 * Compile a shader, deleting failed resources and reporting compiler errors.
 * @param {WebGLRenderingContext} gl
 * @param {number} type
 * @param {string} source
 * @returns {WebGLShader | null}
 */
const createShader = (gl, type, source) => {
  const shader = gl.createShader(type);
  if (!shader) {
    return null;
  }
  gl.shaderSource(shader, source);
  gl.compileShader(shader);
  if (!gl.getShaderParameter(shader, gl.COMPILE_STATUS)) {
    console.warn("Matplotlib shader compile failed", gl.getShaderInfoLog(shader));
    gl.deleteShader(shader);
    return null;
  }
  return shader;
};

/**
 * Link the position/texture shaders and reject an unusable WebGL program.
 * @param {WebGLRenderingContext} gl
 * @returns {WebGLProgram | null}
 */
const createProgram = (gl) => {
  const vertexShader = createShader(gl, gl.VERTEX_SHADER, vertexShaderSource);
  const fragmentShader = createShader(gl, gl.FRAGMENT_SHADER, fragmentShaderSource);
  if (!vertexShader || !fragmentShader) {
    return null;
  }
  const program = gl.createProgram();
  if (!program) {
    return null;
  }
  gl.attachShader(program, vertexShader);
  gl.attachShader(program, fragmentShader);
  gl.linkProgram(program);
  if (!gl.getProgramParameter(program, gl.LINK_STATUS)) {
    console.warn("Matplotlib shader link failed", gl.getProgramInfoLog(program));
    gl.deleteProgram(program);
    return null;
  }
  return program;
};

/**
 * Allocate the texture and vertex buffers needed for repeated RGBA frames.
 * @param {HTMLCanvasElement} canvas
 * @returns {PlotWebglState | null}
 */
const initWebglState = (canvas) => {
  const gl = canvas.getContext("webgl", { alpha: true, premultipliedAlpha: false });
  if (!gl) {
    return null;
  }
  const program = createProgram(gl);
  if (!program) {
    return null;
  }
  const positionLocation = gl.getAttribLocation(program, "a_position");
  const texCoordLocation = gl.getAttribLocation(program, "a_texCoord");
  const textureLocation = gl.getUniformLocation(program, "u_texture");
  const positionBuffer = gl.createBuffer();
  const texCoordBuffer = gl.createBuffer();
  const texture = gl.createTexture();
  if (!positionBuffer || !texCoordBuffer || !texture) {
    return null;
  }
  gl.useProgram(program);
  if (textureLocation !== null) {
    gl.uniform1i(textureLocation, 0);
  }
  gl.bindBuffer(gl.ARRAY_BUFFER, positionBuffer);
  gl.bufferData(
    gl.ARRAY_BUFFER,
    new Float32Array([-1, -1, 1, -1, -1, 1, 1, 1]),
    gl.STATIC_DRAW,
  );
  gl.enableVertexAttribArray(positionLocation);
  gl.vertexAttribPointer(positionLocation, 2, gl.FLOAT, false, 0, 0);
  gl.bindBuffer(gl.ARRAY_BUFFER, texCoordBuffer);
  gl.bufferData(
    gl.ARRAY_BUFFER,
    new Float32Array([0, 0, 1, 0, 0, 1, 1, 1]),
    gl.STATIC_DRAW,
  );
  gl.enableVertexAttribArray(texCoordLocation);
  gl.vertexAttribPointer(texCoordLocation, 2, gl.FLOAT, false, 0, 0);
  gl.bindTexture(gl.TEXTURE_2D, texture);
  gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE);
  gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE);
  gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR);
  gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, gl.LINEAR);
  gl.pixelStorei(gl.UNPACK_FLIP_Y_WEBGL, true);
  return {
    type: "webgl",
    gl,
    program,
    positionLocation,
    texCoordLocation,
    textureLocation,
    positionBuffer,
    texCoordBuffer,
    texture,
    width: 0,
    height: 0,
  };
};

/**
 * Prefer WebGL frame rendering and fall back to a Canvas 2D context.
 * @param {HTMLCanvasElement} canvas
 * @returns {PlotState | null}
 */
const initCanvasState = (canvas) => {
  const webglState = initWebglState(canvas);
  if (webglState) {
    return webglState;
  }
  const ctx = canvas.getContext("2d");
  if (!ctx) {
    return null;
  }
  return {
    type: "2d",
    ctx,
    width: 0,
    height: 0,
  };
};

/**
 * Reuse drawing resources, initializing them on first access.
 * @param {HTMLCanvasElement} canvas
 * @returns {PlotState | null}
 */
const getCanvasState = (canvas) => {
  const cached = matplotlibStates.get(canvas);
  if (cached) {
    return cached;
  }
  const state = initCanvasState(canvas);
  if (state) {
    matplotlibStates.set(canvas, state);
  }
  return state;
};

/**
 * Upload RGBA pixels, reusing texture storage when frame dimensions match.
 * @param {PlotWebglState} state
 * @param {HTMLCanvasElement} canvas
 * @param {number} width
 * @param {number} height
 * @param {Uint8Array} pixels
 * @returns {void}
 */
const renderWebglFrame = (state, canvas, width, height, pixels) => {
  const { gl } = state;
  if (!gl) {
    return;
  }
  const sizeChanged = state.width !== width || state.height !== height;
  if (canvas.width !== width || canvas.height !== height) {
    canvas.width = width;
    canvas.height = height;
    gl.viewport(0, 0, width, height);
  }
  if (sizeChanged) {
    state.width = width;
    state.height = height;
  }
  gl.useProgram(state.program);
  gl.bindBuffer(gl.ARRAY_BUFFER, state.positionBuffer);
  gl.enableVertexAttribArray(state.positionLocation);
  gl.vertexAttribPointer(state.positionLocation, 2, gl.FLOAT, false, 0, 0);
  gl.bindBuffer(gl.ARRAY_BUFFER, state.texCoordBuffer);
  gl.enableVertexAttribArray(state.texCoordLocation);
  gl.vertexAttribPointer(state.texCoordLocation, 2, gl.FLOAT, false, 0, 0);
  gl.activeTexture(gl.TEXTURE0);
  gl.bindTexture(gl.TEXTURE_2D, state.texture);
  if (sizeChanged) {
    gl.texImage2D(
      gl.TEXTURE_2D,
      0,
      gl.RGBA,
      width,
      height,
      0,
      gl.RGBA,
      gl.UNSIGNED_BYTE,
      pixels,
    );
  } else {
    gl.texSubImage2D(
      gl.TEXTURE_2D,
      0,
      0,
      0,
      width,
      height,
      gl.RGBA,
      gl.UNSIGNED_BYTE,
      pixels,
    );
  }
  gl.clearColor(0, 0, 0, 0);
  gl.clear(gl.COLOR_BUFFER_BIT);
  gl.drawArrays(gl.TRIANGLE_STRIP, 0, 4);
};

/**
 * Render RGBA pixels with Canvas 2D without copying ordinary array buffers.
 * @param {PlotCanvasState} state
 * @param {HTMLCanvasElement} canvas
 * @param {number} width
 * @param {number} height
 * @param {Uint8Array} pixels
 * @returns {void}
 */
const renderCanvasFrame = (state, canvas, width, height, pixels) => {
  const { ctx } = state;
  if (!ctx) {
    return;
  }
  if (canvas.width !== width || canvas.height !== height) {
    canvas.width = width;
    canvas.height = height;
    state.width = width;
    state.height = height;
  }
  const clamped =
    pixels.buffer instanceof ArrayBuffer
      ? new Uint8ClampedArray(pixels.buffer, pixels.byteOffset, pixels.byteLength)
      : new Uint8ClampedArray(pixels);
  const image = new ImageData(clamped, width, height);
  ctx.putImageData(image, 0, 0);
};

/**
 * Create a focusable plot host with a resizable drawing canvas.
 * @returns {PlotElement}
 */
export const createMatplotlibElement = () => {
  /** @type {PlotElement} */
  const container = document.createElement("div");
  container.style.position = "relative";
  container.style.display = "block";
  container.style.width = "100%";
  container.style.height = "100%";
  container.tabIndex = 0;

  const canvas = document.createElement("canvas");
  canvas.style.position = "absolute";
  canvas.style.top = "0";
  canvas.style.left = "0";
  canvas.style.display = "block";
  canvas.style.width = "100%";
  canvas.style.height = "100%";
  canvas.tabIndex = 0;
  canvas.addEventListener("mousedown", () => {
    container.focus();
  });
  canvas.addEventListener("contextmenu", (event) => {
    event.preventDefault();
  });
  container.appendChild(canvas);
  container.tkvMatplotlibCanvas = canvas;
  container.tkvCanvasElement = canvas;

  if (typeof ResizeObserver !== "undefined") {
    const observer = new ResizeObserver((entries) => {
      entries.forEach((entry) => {
        if (entry.target !== container) {
          return;
        }
        const { width, height } = entry.contentRect;
        emitMatplotlibContainerSize(container, width, height);
      });
    });
    observer.observe(container);
    container.tkvMatplotlibObserver = observer;
  }

  return container;
};

/**
 * Reuse the zoom overlay or create it above the current plot surface.
 * @param {HTMLCanvasElement} canvas
 * @returns {HTMLDivElement | null}
 */
const ensureRubberband = (canvas) => {
  let overlay = matplotlibRubberbands.get(canvas);
  if (overlay && overlay.isConnected) {
    return overlay;
  }
  const parent = canvas.parentElement;
  if (!parent) {
    return null;
  }
  const style = window.getComputedStyle(parent);
  if (style.position === "static") {
    parent.style.position = "relative";
  }
  overlay = document.createElement("div");
  overlay.classList.add("tkv-matplotlib-rubberband");
  overlay.style.position = "absolute";
  overlay.style.pointerEvents = "none";
  overlay.style.display = "none";
  overlay.style.zIndex = "2";
  parent.appendChild(overlay);
  matplotlibRubberbands.set(canvas, overlay);
  return overlay;
};

/**
 * Translate bottom-left-origin plot coordinates into overlay CSS pixels.
 * @param {HTMLCanvasElement} canvas
 * @param {RubberbandRect | null} rect
 * @returns {RectMetrics | null}
 */
const resolveRubberbandMetrics = (canvas, rect) => {
  if (!rect) {
    return null;
  }
  const parent = canvas.parentElement;
  if (!parent) {
    return null;
  }
  const rectCanvas = canvas.getBoundingClientRect();
  const rectParent = parent.getBoundingClientRect();
  if (!rectCanvas.width || !rectCanvas.height || !canvas.width || !canvas.height) {
    return null;
  }
  const x0 = Number(rect.x0);
  const y0 = Number(rect.y0);
  const x1 = Number(rect.x1);
  const y1 = Number(rect.y1);
  if ([x0, y0, x1, y1].some((value) => Number.isNaN(value))) {
    return null;
  }
  const xMin = Math.min(x0, x1);
  const xMax = Math.max(x0, x1);
  const yMin = Math.min(y0, y1);
  const yMax = Math.max(y0, y1);
  const domYMin = canvas.height - yMax;
  const domYMax = canvas.height - yMin;
  const scaleX = rectCanvas.width / canvas.width;
  const scaleY = rectCanvas.height / canvas.height;
  const left = rectCanvas.left - rectParent.left + xMin * scaleX;
  const top = rectCanvas.top - rectParent.top + domYMin * scaleY;
  const width = (xMax - xMin) * scaleX;
  const height = (domYMax - domYMin) * scaleY;
  return { left, top, width, height };
};

/**
 * Position the zoom-selection overlay in canvas coordinates, or hide it.
 * @param {PlotElement | HTMLCanvasElement | null} element
 * @param {RubberbandRect | null} rect - Bottom-left-origin plot coordinates.
 * @returns {void}
 */
export const updateMatplotlibRubberband = (element, rect) => {
  const canvas = resolveMatplotlibCanvas(element);
  if (!canvas) {
    return;
  }
  const overlay = ensureRubberband(canvas);
  if (!overlay) {
    return;
  }
  const metrics = resolveRubberbandMetrics(canvas, rect);
  if (!metrics || !rect) {
    overlay.style.display = "none";
    return;
  }
  overlay.style.display = "block";
  overlay.style.left = `${metrics.left}px`;
  overlay.style.top = `${metrics.top}px`;
  overlay.style.width = `${metrics.width}px`;
  overlay.style.height = `${metrics.height}px`;
};

/**
 * Render an RGBA frame with WebGL when available, otherwise Canvas 2D.
 * @param {PlotElement | HTMLCanvasElement | null} element
 * @param {number} width - Pixel width of the frame.
 * @param {number} height - Pixel height of the frame.
 * @param {Uint8Array} pixels - Exactly width * height * 4 bytes.
 * @returns {void}
 */
export const renderMatplotlibFrame = (element, width, height, pixels) => {
  const canvas = resolveMatplotlibCanvas(element);
  if (!canvas) {
    return;
  }
  const state = getCanvasState(canvas);
  if (!state) {
    return;
  }
  if (state.type === "webgl") {
    renderWebglFrame(state, canvas, width, height, pixels);
  } else {
    renderCanvasFrame(state, canvas, width, height, pixels);
  }
};
