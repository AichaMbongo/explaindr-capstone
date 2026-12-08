'use strict';
const { app, BrowserWindow, dialog, ipcMain, shell } = require('electron');
const { spawn } = require('node:child_process');
const fs = require('node:fs');
const path = require('node:path');
const net = require('node:net');

let backend;
let window;
let log;
let baseURL;
let shuttingDown = false;
if (!app.requestSingleInstanceLock()) app.quit();
else {
  app.on('second-instance', () => {
    if (window) { if (window.isMinimized()) window.restore(); window.show(); window.focus(); }
  });
  app.whenReady().then(start).catch(error => {
    dialog.showErrorBox('ExplainDR could not start', `${error.message}\nYour existing records have not been removed.`);
    app.quit();
  });
}

async function availablePort() {
  return new Promise((resolve, reject) => {
    const server = net.createServer();
    server.once('error', reject);
    server.listen(0, '127.0.0.1', () => {
      const port = server.address().port;
      server.close(() => resolve(port));
    });
  });
}

async function start() {
  const dataDirectory = process.env.EXPLAINDR_DESKTOP_DATA_DIR || path.join(process.env.LOCALAPPDATA || path.join(app.getPath('home'), 'AppData', 'Local'), 'ExplainDR');
  fs.mkdirSync(dataDirectory, { recursive: true });
  log = fs.openSync(path.join(dataDirectory, 'desktop-startup.log'), 'a');
  fs.writeSync(log, 'Starting ExplainDR desktop.\n');
  const port = await availablePort();
  baseURL = `http://127.0.0.1:${port}`;
  const runtime = path.join(process.resourcesPath, 'runtime');
  const executable = path.join(runtime, 'python.exe');
  const args = ['-B', path.join(runtime, 'app', 'backend', 'desktop_server.py'), '--port', String(port), '--data-dir', dataDirectory];
  if (process.env.EXPLAINDR_VERIFY_OFFLINE === '1') args.push('--block-external-network');
  backend = spawn(executable, args, {
    windowsHide: true, stdio: ['ignore', log, log],
    env: { ...process.env, EXPLAINDR_FRONTEND_DIST: path.join(runtime, 'app', 'frontend', 'dist'), HF_HUB_OFFLINE: '1', TRANSFORMERS_OFFLINE: '1' },
  });
  let backendError;
  backend.on('error', error => { backendError = error; });
  backend.on('exit', code => {
    if (!shuttingDown && window) {
      dialog.showErrorBox('ExplainDR stopped', 'The local analysis service stopped. Close and reopen ExplainDR. Your saved records remain on this computer.');
      app.quit();
    }
  });
  const deadline = Date.now() + 120000;
  let ready = false;
  while (Date.now() < deadline) {
    if (backendError) throw backendError;
    if (backend.exitCode !== null) throw new Error('The local service stopped. See desktop-startup.log in the ExplainDR data folder.');
    try {
      const response = await fetch(`${baseURL}/api/health`, { signal: AbortSignal.timeout(1500) });
      const status = await response.json();
      if (response.ok && status.model_loaded) { ready = true; break; }
    } catch { /* Model startup can take a few seconds. */ }
    await new Promise(resolve => setTimeout(resolve, 500));
  }
  if (!ready) throw new Error('The local model did not become ready within two minutes. See desktop-startup.log in the ExplainDR data folder.');
  fs.writeSync(log, 'Local model ready; opening application window.\n');
  window = new BrowserWindow({
    width: 1440, height: 960, minWidth: 1000, minHeight: 700,
    title: 'ExplainDR — Offline research prototype',
    webPreferences: {
      preload: path.join(__dirname, 'preload.cjs'), contextIsolation: true,
      nodeIntegration: false, sandbox: true, spellcheck: false,
    },
  });
  window.setMenuBarVisibility(false);
  window.webContents.on('page-title-updated', event => event.preventDefault());
  window.webContents.session.webRequest.onBeforeRequest({ urls: ['http://*/*', 'https://*/*'] }, (request, callback) => {
    callback({ cancel: new URL(request.url).origin !== baseURL });
  });
  window.webContents.session.setPermissionRequestHandler((_contents, _permission, callback) => callback(false));
  window.webContents.setWindowOpenHandler(({ url }) => {
    if (url.startsWith('https://')) void shell.openExternal(url);
    return { action: 'deny' };
  });
  window.webContents.on('will-navigate', (event, url) => {
    if (new URL(url).origin !== baseURL) {
      event.preventDefault();
      if (url.startsWith('https://')) void shell.openExternal(url);
    }
  });
  await window.loadURL(baseURL);
  window.show();
  window.focus();
  fs.writeSync(log, 'Application window loaded.\n');
}

ipcMain.handle('explaindr:save-report', async event => {
  if (!window || event.sender !== window.webContents || !event.senderFrame ||
      new URL(event.senderFrame.url).origin !== baseURL) throw new Error('Report request is unavailable.');
  const choice = await dialog.showSaveDialog(window, {
    title: 'Save screening report',
    defaultPath: path.join(app.getPath('documents'), 'ExplainDR-Screening-Report.pdf'),
    filters: [{ name: 'PDF report', extensions: ['pdf'] }],
  });
  if (choice.canceled || !choice.filePath) return { saved: false };
  const pdf = await window.webContents.printToPDF({ printBackground: true, pageSize: 'A4', preferCSSPageSize: true });
  await fs.promises.writeFile(choice.filePath, pdf);
  return { saved: true };
});

app.on('window-all-closed', () => app.quit());
app.on('before-quit', () => { shuttingDown = true; backend?.kill(); });
app.on('will-quit', () => { if (log !== undefined) fs.closeSync(log); });
