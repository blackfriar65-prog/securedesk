const state = {
  role: "host",
  roomId: "",
  peerId: "",
  ws: null,
  pc: null,
  key: null,
  dataChannel: null,
  localStream: null,
  approved: false,
};

const els = {
  form: document.querySelector("#sessionForm"),
  hostMode: document.querySelector("#hostMode"),
  supportMode: document.querySelector("#supportMode"),
  roomInput: document.querySelector("#roomInput"),
  passphraseInput: document.querySelector("#passphraseInput"),
  relayInput: document.querySelector("#relayInput"),
  createRoomButton: document.querySelector("#createRoomButton"),
  connectButton: document.querySelector("#connectButton"),
  shareButton: document.querySelector("#shareButton"),
  stopButton: document.querySelector("#stopButton"),
  allowControlInput: document.querySelector("#allowControlInput"),
  remoteVideo: document.querySelector("#remoteVideo"),
  emptyState: document.querySelector("#emptyState"),
  activityLog: document.querySelector("#activityLog"),
  verifyCode: document.querySelector("#verifyCode"),
  connectionDot: document.querySelector("#connectionDot"),
  connectionState: document.querySelector("#connectionState"),
  screenStage: document.querySelector("#screenStage"),
};

const encoder = new TextEncoder();
const decoder = new TextDecoder();
const defaultRelayUrl = location.protocol.startsWith("http") ? location.origin : "";

function getRelayUrl() {
  const value = els.relayInput.value.trim().replace(/\/$/, "");
  if (!value) {
    throw new Error("Enter a relay URL");
  }
  const url = new URL(value);
  if (!["http:", "https:"].includes(url.protocol)) {
    throw new Error("Relay URL must start with http:// or https://");
  }
  localStorage.setItem("securedesk.relayUrl", url.origin);
  return url.origin;
}

function toWebSocketUrl(relayUrl, roomId, role) {
  const url = new URL(relayUrl);
  url.protocol = url.protocol === "https:" ? "wss:" : "ws:";
  url.pathname = "/ws";
  url.search = new URLSearchParams({ room: roomId, role }).toString();
  return url.toString();
}

function setRole(role) {
  state.role = role;
  els.hostMode.classList.toggle("active", role === "host");
  els.supportMode.classList.toggle("active", role === "support");
  els.createRoomButton.disabled = role !== "host";
  els.shareButton.textContent = role === "host" ? "Share screen" : "Waiting for host";
  log(`Mode set to ${role}.`);
}

function log(message) {
  const item = document.createElement("li");
  item.textContent = `${new Date().toLocaleTimeString()} - ${message}`;
  els.activityLog.prepend(item);
  while (els.activityLog.children.length > 40) {
    els.activityLog.lastElementChild.remove();
  }
}

function setConnection(label, live = false) {
  els.connectionState.textContent = label;
  els.connectionDot.classList.toggle("live", live);
}

function bytesToBase64(bytes) {
  let binary = "";
  bytes.forEach((byte) => {
    binary += String.fromCharCode(byte);
  });
  return btoa(binary);
}

function base64ToBytes(value) {
  return Uint8Array.from(atob(value), (char) => char.charCodeAt(0));
}

async function deriveSessionKey(roomId, passphrase) {
  const material = await crypto.subtle.importKey(
    "raw",
    encoder.encode(passphrase),
    "PBKDF2",
    false,
    ["deriveKey", "deriveBits"]
  );
  const salt = encoder.encode(`securedesk:v1:${roomId}`);
  const key = await crypto.subtle.deriveKey(
    { name: "PBKDF2", salt, iterations: 180000, hash: "SHA-256" },
    material,
    { name: "AES-GCM", length: 256 },
    false,
    ["encrypt", "decrypt"]
  );
  const bits = await crypto.subtle.deriveBits(
    { name: "PBKDF2", salt, iterations: 180000, hash: "SHA-256" },
    material,
    128
  );
  return { key, verifyCode: formatVerifyCode(new Uint8Array(bits)) };
}

function formatVerifyCode(bytes) {
  const hex = [...bytes.slice(0, 4)].map((byte) => byte.toString(16).padStart(2, "0")).join("");
  return `${hex.slice(0, 4)}-${hex.slice(4, 8)}`.toUpperCase();
}

async function encryptSignal(payload) {
  const iv = crypto.getRandomValues(new Uint8Array(12));
  const plaintext = encoder.encode(JSON.stringify(payload));
  const ciphertext = await crypto.subtle.encrypt({ name: "AES-GCM", iv }, state.key, plaintext);
  return {
    v: 1,
    iv: bytesToBase64(iv),
    data: bytesToBase64(new Uint8Array(ciphertext)),
  };
}

async function decryptSignal(body) {
  const plaintext = await crypto.subtle.decrypt(
    { name: "AES-GCM", iv: base64ToBytes(body.iv) },
    state.key,
    base64ToBytes(body.data)
  );
  return JSON.parse(decoder.decode(plaintext));
}

async function sendSignal(payload) {
  if (!state.ws || state.ws.readyState !== WebSocket.OPEN) {
    throw new Error("WebSocket is not connected");
  }
  state.ws.send(JSON.stringify({ type: "signal", body: await encryptSignal(payload) }));
}

async function createRoom() {
  const relayUrl = getRelayUrl();
  const response = await fetch(`${relayUrl}/api/rooms`, { method: "POST" });
  if (!response.ok) {
    throw new Error("Could not create room");
  }
  const { roomId, ttlSeconds } = await response.json();
  els.roomInput.value = roomId;
  log(`Room ${roomId} created. Expires in ${Math.round(ttlSeconds / 60)} minutes.`);
}

function createPeerConnection() {
  const pc = new RTCPeerConnection({
    iceServers: [{ urls: "stun:stun.l.google.com:19302" }],
  });

  pc.onicecandidate = ({ candidate }) => {
    if (candidate) {
      sendSignal({ kind: "candidate", candidate }).catch((error) => log(error.message));
    }
  };

  pc.onconnectionstatechange = () => {
    const live = ["connected", "completed"].includes(pc.connectionState);
    setConnection(`WebRTC ${pc.connectionState}`, live);
  };

  pc.ontrack = (event) => {
    const [stream] = event.streams;
    els.remoteVideo.srcObject = stream;
    els.emptyState.hidden = true;
    log("Remote screen stream is live.");
  };

  pc.ondatachannel = (event) => {
    bindDataChannel(event.channel);
  };

  if (state.role === "host") {
    bindDataChannel(pc.createDataChannel("control-intent", { ordered: true }));
  }

  state.pc = pc;
  return pc;
}

function bindDataChannel(channel) {
  state.dataChannel = channel;
  channel.onopen = () => log("Encrypted control-intent channel opened.");
  channel.onclose = () => log("Control-intent channel closed.");
  channel.onmessage = (event) => {
    const message = JSON.parse(event.data);
    if (state.role === "host") {
      if (!els.allowControlInput.checked) {
        log("Blocked remote control intent because host permission is off.");
        return;
      }
      log(`Remote intent: ${message.type} at ${message.x ?? "-"}, ${message.y ?? "-"}.`);
    }
  };
}

async function connect() {
  state.roomId = els.roomInput.value.trim().toUpperCase();
  const passphrase = els.passphraseInput.value;
  const relayUrl = getRelayUrl();
  if (!state.roomId) {
    throw new Error("Enter a room code");
  }
  if (passphrase.length < 10) {
    throw new Error("Use a passphrase with at least 10 characters");
  }

  const derived = await deriveSessionKey(state.roomId, passphrase);
  state.key = derived.key;
  els.verifyCode.textContent = derived.verifyCode;

  createPeerConnection();
  state.ws = new WebSocket(toWebSocketUrl(relayUrl, state.roomId, state.role));
  state.ws.onopen = () => {
    setConnection("Relay connected", true);
    log("Encrypted relay connected.");
  };
  state.ws.onclose = () => {
    setConnection("Relay disconnected", false);
    log("Relay disconnected.");
  };
  state.ws.onerror = () => log("Relay connection error.");
  state.ws.onmessage = handleRelayMessage;

  els.connectButton.disabled = true;
  els.shareButton.disabled = state.role !== "host";
  els.stopButton.disabled = false;
  els.allowControlInput.disabled = state.role !== "host";
}

async function handleRelayMessage(event) {
  const message = JSON.parse(event.data);
  if (message.type === "joined") {
    state.peerId = message.peerId;
    log(`Joined as ${message.role}.`);
    return;
  }
  if (message.type === "peer-joined") {
    log(`${message.role} joined the room.`);
    if (state.role === "host") {
      const accepted = window.confirm("A supporter joined this room. Allow this encrypted session?");
      state.approved = accepted;
      await sendSignal({ kind: accepted ? "approved" : "rejected" });
      if (accepted && state.localStream) {
        await negotiate();
      }
    }
    return;
  }
  if (message.type === "peer-left") {
    log(`${message.role} left the room.`);
    return;
  }
  if (message.type === "error") {
    log(message.message);
    return;
  }
  if (message.type !== "signal") {
    return;
  }

  let signal;
  try {
    signal = await decryptSignal(message.body);
  } catch {
    log("Could not decrypt a signaling message. Check the room passphrase.");
    return;
  }
  await handleSignal(signal);
}

async function handleSignal(signal) {
  const pc = state.pc;
  if (!pc) return;

  if (signal.kind === "approved") {
    state.approved = true;
    log("Host approved this session.");
    return;
  }
  if (signal.kind === "rejected") {
    log("Host rejected this session.");
    stopSession();
    return;
  }
  if (signal.kind === "offer") {
    await pc.setRemoteDescription(signal.description);
    const answer = await pc.createAnswer();
    await pc.setLocalDescription(answer);
    await sendSignal({ kind: "answer", description: pc.localDescription });
    log("Encrypted answer sent.");
    return;
  }
  if (signal.kind === "answer") {
    await pc.setRemoteDescription(signal.description);
    log("Encrypted answer received.");
    return;
  }
  if (signal.kind === "candidate" && signal.candidate) {
    await pc.addIceCandidate(signal.candidate);
  }
}

async function shareScreen() {
  if (state.role !== "host") return;
  if (!navigator.mediaDevices?.getDisplayMedia) {
    throw new Error("Screen sharing is not available in this browser");
  }
  state.localStream = await navigator.mediaDevices.getDisplayMedia({
    video: { frameRate: { ideal: 30, max: 30 } },
    audio: false,
  });
  els.remoteVideo.srcObject = state.localStream;
  els.emptyState.hidden = true;
  state.localStream.getTracks().forEach((track) => {
    track.onended = () => stopSession(false);
    state.pc.addTrack(track, state.localStream);
  });
  log("Host screen sharing started.");
  if (state.approved) {
    await negotiate();
  }
}

async function negotiate() {
  const offer = await state.pc.createOffer();
  await state.pc.setLocalDescription(offer);
  await sendSignal({ kind: "offer", description: state.pc.localDescription });
  log("Encrypted offer sent.");
}

function sendControlIntent(type, event) {
  if (state.role !== "support" || !state.dataChannel || state.dataChannel.readyState !== "open") {
    return;
  }
  const rect = els.screenStage.getBoundingClientRect();
  const payload = {
    type,
    x: Number(((event.clientX - rect.left) / rect.width).toFixed(4)),
    y: Number(((event.clientY - rect.top) / rect.height).toFixed(4)),
    buttons: event.buttons,
  };
  state.dataChannel.send(JSON.stringify(payload));
}

function stopSession(resetForm = true) {
  state.localStream?.getTracks().forEach((track) => track.stop());
  state.localStream = null;
  state.dataChannel?.close();
  state.dataChannel = null;
  state.pc?.close();
  state.pc = null;
  state.ws?.close();
  state.ws = null;
  state.approved = false;
  els.remoteVideo.srcObject = null;
  els.emptyState.hidden = false;
  els.shareButton.disabled = true;
  els.stopButton.disabled = true;
  els.allowControlInput.checked = false;
  els.allowControlInput.disabled = true;
  if (resetForm) {
    els.connectButton.disabled = false;
  }
  setConnection("Offline", false);
  log("Session stopped.");
}

els.hostMode.addEventListener("click", () => setRole("host"));
els.supportMode.addEventListener("click", () => setRole("support"));
els.createRoomButton.addEventListener("click", () => createRoom().catch((error) => log(error.message)));
els.form.addEventListener("submit", (event) => {
  event.preventDefault();
  connect().catch((error) => {
    els.connectButton.disabled = false;
    log(error.message);
  });
});
els.shareButton.addEventListener("click", () => shareScreen().catch((error) => log(error.message)));
els.stopButton.addEventListener("click", () => stopSession());
els.screenStage.addEventListener("pointermove", (event) => sendControlIntent("pointermove", event));
els.screenStage.addEventListener("pointerdown", (event) => sendControlIntent("pointerdown", event));
els.screenStage.addEventListener("pointerup", (event) => sendControlIntent("pointerup", event));
window.addEventListener("keydown", (event) => {
  if (state.role === "support" && state.dataChannel?.readyState === "open") {
    state.dataChannel.send(JSON.stringify({ type: "keydown", key: event.key }));
  }
});

if ("serviceWorker" in navigator && location.protocol === "https:") {
  navigator.serviceWorker.register("/service-worker.js").catch(() => {});
}

els.relayInput.value = localStorage.getItem("securedesk.relayUrl") || defaultRelayUrl;
setRole("host");
setConnection("Offline", false);
