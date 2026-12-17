/// <reference path="./typedef.d.ts" />

import { parseBridgeMessage } from "./protocol.js";

const binaryDecoder = new TextDecoder();
const binaryMagic = "TKWV";
const binaryHeaderSize = 16;
const binaryFrameTypeRgba = 1;
const binaryVersion = 1;

/**
 * Decode a TKWV v1 RGBA frame, rejecting unsupported or truncated messages. The
 * returned pixels are a view into the input buffer, not a copy.
 * @param {unknown} buffer
 * @returns {BinaryFrame | null}
 */
const parseBinaryFrame = (buffer) => {
  if (!(buffer instanceof ArrayBuffer)) {
    return null;
  }
  if (buffer.byteLength < binaryHeaderSize) {
    return null;
  }
  const view = new DataView(buffer);
  const magic = binaryDecoder.decode(new Uint8Array(buffer, 0, 4));
  if (magic !== binaryMagic) {
    return null;
  }
  const version = view.getUint8(4);
  const frameType = view.getUint8(5);
  if (version !== binaryVersion || frameType !== binaryFrameTypeRgba) {
    return null;
  }
  const idLength = view.getUint16(6, false);
  const width = view.getUint32(8, false);
  const height = view.getUint32(12, false);
  const idStart = binaryHeaderSize;
  const idEnd = idStart + idLength;
  if (buffer.byteLength < idEnd) {
    return null;
  }
  const id = binaryDecoder.decode(new Uint8Array(buffer, idStart, idLength));
  const pixelOffset = idEnd;
  const expectedLength = width * height * 4;
  if (buffer.byteLength < pixelOffset + expectedLength) {
    return null;
  }
  const pixels = new Uint8Array(buffer, pixelOffset, expectedLength);
  return { id, width, height, pixels };
};

/**
 * Create a bridge that queues events until connect() opens the WebSocket. Repeated
 * connect() calls reuse an open or connecting socket. A closed socket is replaced only
 * on an explicit connect() call; reconnect is not automatic.
 * @param {SocketBridgeOptions} options
 * @returns {SocketBridge}
 */
export const createSocketBridge = ({ url, onMessage, onBinaryFrame }) => {
  /** @type {OutboundEventMessage[]} */
  const outboundQueue = [];
  /** @type {WebSocket | null} */
  let socket = null;

  /**
   * Send immediately when open, otherwise retain the message in FIFO order.
   * @param {OutboundEventMessage} payload
   * @returns {void}
   */
  const sendMessage = (payload) => {
    if (socket && socket.readyState === WebSocket.OPEN) {
      socket.send(JSON.stringify(payload));
    } else {
      outboundQueue.push(payload);
    }
  };

  /**
   * Drain queued events once the socket is open.
   * @returns {void}
   */
  const flushQueue = () => {
    if (!socket || socket.readyState !== WebSocket.OPEN) {
      return;
    }
    while (outboundQueue.length > 0) {
      socket.send(JSON.stringify(outboundQueue.shift()));
    }
  };

  /**
   * Dispatch JSON commands or binary RGBA frames to their optional callbacks.
   * @param {MessageEvent<string | ArrayBuffer | Blob>} event
   * @returns {Promise<void>}
   */
  const handleSocketMessage = async (event) => {
    if (typeof event.data === "string") {
      try {
        const message = parseBridgeMessage(event.data);
        if (message && onMessage) {
          onMessage(message);
        }
      } catch (error) {
        console.warn("Bad websocket payload", error);
      }
      return;
    }
    let buffer = null;
    try {
      if (event.data instanceof ArrayBuffer) {
        buffer = event.data;
      } else if (event.data instanceof Blob) {
        buffer = await event.data.arrayBuffer();
      }
    } catch (error) {
      console.warn("Bad websocket frame", error);
      return;
    }
    if (!buffer) {
      return;
    }
    const frame = parseBinaryFrame(buffer);
    if (frame && onBinaryFrame) {
      onBinaryFrame(frame);
    }
  };

  /**
   * Open a connection unless one is already active.
   * @returns {void}
   */
  const connect = () => {
    if (
      socket &&
      (socket.readyState === WebSocket.OPEN ||
        socket.readyState === WebSocket.CONNECTING)
    ) {
      return;
    }
    socket = new WebSocket(url);
    socket.binaryType = "arraybuffer";
    socket.addEventListener("open", () => {
      flushQueue();
    });
    socket.addEventListener("message", handleSocketMessage);
    socket.addEventListener("error", (event) => {
      console.warn("Websocket error", event);
    });
    socket.addEventListener("close", () => {
      console.warn("Websocket closed; queued events stay buffered until reconnect");
    });
  };

  /**
   * Queue or send a Tk widget event with an empty payload by default.
   * @param {string} id - Widget identifier assigned by the Python bridge.
   * @param {string} event - Tk event name or widget callback name.
   * @param {EventPayload} [payload]
   * @returns {void}
   */
  const sendEvent = (id, event, payload) => {
    sendMessage({
      type: "event",
      id,
      event,
      payload: payload || {},
    });
  };

  return { connect, sendEvent };
};
