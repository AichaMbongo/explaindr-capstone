'use strict';
const { contextBridge, ipcRenderer } = require('electron');
contextBridge.exposeInMainWorld('explaindrDesktop', {
  saveReport: () => ipcRenderer.invoke('explaindr:save-report'),
});
