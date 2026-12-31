const { app, BrowserWindow, shell } = require('electron')
const { pathToFileURL } = require('url')
const path = require('path')
const { spawn, execSync } = require('child_process')
const http = require('http')
const fs = require('fs')

const isDev = process.env.NODE_ENV === 'development' || !app.isPackaged
const BACKEND_PORT = Number(process.env.BACKEND_PORT) || 18765
const BACKEND_URL = `http://127.0.0.1:${BACKEND_PORT}`
let backendProcess = null
let didStartBackend = false

/**
 * Vérifie si le serveur Django local répond déjà sur le port configuré
 */
function checkBackendHealth(timeoutMs = 800) {
  return new Promise((resolve) => {
    const req = http.get(`${BACKEND_URL}/api/`, (res) => {
      resolve(true)
    })
    req.on('error', () => resolve(false))
    req.setTimeout(timeoutMs, () => {
      req.destroy()
      resolve(false)
    })
  })
}

/**
 * Attend que le serveur Django devienne prêt
 */
async function waitForBackend(maxRetries = 15, delayMs = 500) {
  for (let i = 0; i < maxRetries; i++) {
    const isUp = await checkBackendHealth(400)
    if (isUp) return true
    await new Promise((r) => setTimeout(r, delayMs))
  }
  return false
}

function findBackendDir() {
  const candidatePaths = [
    ...(process.env.BACKEND_DIR ? [path.resolve(process.env.BACKEND_DIR)] : []),
    // 1. Depuis dev / source (frontend/electron -> App/backend)
    path.resolve(__dirname, '../../backend'),
    // 2. Depuis dist-app/Licence Pro Madagascar-win32-x64/resources/app.asar/electron -> App/backend
    path.resolve(__dirname, '../../../../../backend'),
    // 3. Depuis l'emplacement de l'exécutable (.exe -> App/backend)
    path.resolve(path.dirname(process.execPath), '../../../backend'),
    path.resolve(path.dirname(process.execPath), '../../backend'),
  ]

  for (const p of candidatePaths) {
    try {
      if (fs.existsSync(path.join(p, 'manage.py'))) {
        return p
      }
    } catch (e) {}
  }
  return null
}

/**
 * Démarre le serveur local Django si celui-ci n'est pas déjà actif
 */
async function ensureBackendServer() {
  const alreadyUp = await checkBackendHealth(800)
  if (alreadyUp) {
    console.log(`[Electron] Serveur local Django déjà actif sur ${BACKEND_URL}`)
    return
  }

  // Localisation du dossier backend et de l'interpréteur Python dans .venv
  const backendDir = findBackendDir()
  if (!backendDir) {
    console.warn('[Electron] Dossier backend introuvable.')
    return
  }

  const venvPythonWin = path.join(backendDir, '.venv', 'Scripts', 'python.exe')
  const venvPythonUnix = path.join(backendDir, '.venv', 'bin', 'python')

  let pythonExec = 'python'
  if (process.platform === 'win32' && fs.existsSync(venvPythonWin)) {
    pythonExec = venvPythonWin
  } else if (fs.existsSync(venvPythonUnix)) {
    pythonExec = venvPythonUnix
  }

  const managePy = path.join(backendDir, 'manage.py')
  if (!fs.existsSync(managePy)) {
    console.warn('[Electron] Fichier manage.py introuvable à:', managePy)
    return
  }

  console.log(`[Electron] Lancement automatique du serveur Django : ${pythonExec} ${managePy} runserver 127.0.0.1:${BACKEND_PORT}`)

  try {
    backendProcess = spawn(pythonExec, [managePy, 'runserver', `127.0.0.1:${BACKEND_PORT}`, '--noreload'], {
      cwd: backendDir,
      stdio: ['ignore', 'pipe', 'pipe'],
      windowsHide: true,
    })
    didStartBackend = true

    backendProcess.stdout.on('data', (data) => {
      const msg = data.toString().trim()
      if (msg) console.log(`[Django] ${msg}`)
    })

    backendProcess.stderr.on('data', (data) => {
      const msg = data.toString().trim()
      if (msg) console.error(`[Django] ${msg}`)
    })

    backendProcess.on('error', (err) => {
      console.error('[Electron] Erreur processus Django:', err)
    })

    backendProcess.on('exit', (code, signal) => {
      console.log(`[Electron] Django arrêté (code: ${code}, signal: ${signal})`)
      backendProcess = null
      didStartBackend = false
    })

    // On attend quelques secondes que Django soit prêt
    const ready = await waitForBackend(20, 400)
    if (ready) {
      console.log(`[Electron] ✓ Serveur Django local prêt et opérationnel sur ${BACKEND_URL}`)
    } else {
      console.warn('[Electron] Le serveur Django a été lancé mais met du temps à répondre.')
    }
  } catch (err) {
    console.error('[Electron] Échec lors du lancement du serveur Django:', err)
  }
}

/**
 * Arrête proprement le processus Django si c'est Electron qui l'a démarré
 */
function stopBackendServer() {
  if (backendProcess && didStartBackend) {
    console.log('[Electron] Arrêt du serveur Django local...')
    try {
      if (process.platform === 'win32') {
        execSync(`taskkill /pid ${backendProcess.pid} /T /F 2>nul`)
      } else {
        backendProcess.kill('SIGTERM')
      }
    } catch (e) {
      // Processus déjà terminé
    }
    backendProcess = null
    didStartBackend = false
  }
}

let mainWindow = null

// Empêche le lancement de multiples instances en tâche de fond
const gotTheLock = app.requestSingleInstanceLock()
if (!gotTheLock) {
  app.quit()
} else {
  app.on('second-instance', () => {
    if (mainWindow) {
      if (mainWindow.isMinimized()) mainWindow.restore()
      mainWindow.focus()
    }
  })
}

function createWindow() {
  mainWindow = new BrowserWindow({
    width: 1280,
    height: 820,
    minWidth: 1024,
    minHeight: 700,
    title: 'Licence Pro Madagascar',
    backgroundColor: '#080c14',
    show: true,
    webPreferences: {
      nodeIntegration: false,
      contextIsolation: true,
      sandbox: true,
    },
    autoHideMenuBar: true,
  })

  function openExternalIfSafe(rawUrl) {
    try {
      const parsed = new URL(rawUrl)
      if (parsed.protocol === 'http:' || parsed.protocol === 'https:') {
        shell.openExternal(parsed.href)
      }
    } catch (e) {
      // URL invalide ignorée
    }
  }

  // Bloque l'ouverture de fenêtres enfants et ouvre les liens http(s) dans le navigateur système
  mainWindow.webContents.setWindowOpenHandler(({ url }) => {
    openExternalIfSafe(url)
    return { action: 'deny' }
  })

  // Restreint la navigation aux URLs autorisées de l'application (localhost en dev ou dist/index.html)
  const appIndexUrl = pathToFileURL(path.join(__dirname, '../dist/index.html')).href.toLowerCase()
  mainWindow.webContents.on('will-navigate', (event, url) => {
    try {
      const parsed = new URL(url)
      const isAllowedDev = isDev && parsed.origin === 'http://localhost:5173'
      const baseUrl = parsed.href.split('#')[0].split('?')[0].toLowerCase()
      const isAllowedFile = parsed.protocol === 'file:' && baseUrl === appIndexUrl
      if (isAllowedDev || isAllowedFile) {
        return
      }
      event.preventDefault()
      if (parsed.protocol === 'http:' || parsed.protocol === 'https:') {
        shell.openExternal(parsed.href)
      }
    } catch (e) {
      event.preventDefault()
    }
  })

  // Permet d'ouvrir la console de diagnostic avec F12 ou Ctrl+Shift+I (en dev uniquement)
  if (isDev) {
    mainWindow.webContents.on('before-input-event', (event, input) => {
      if (input.key === 'F12' || (input.control && input.shift && input.key.toLowerCase() === 'i')) {
        mainWindow.webContents.toggleDevTools()
      }
    })
  }

  // Sécurité anti-écran noir : si une navigation échoue hors de index.html, restaurer l'application
  mainWindow.webContents.on('did-fail-load', (event, errorCode, errorDescription, validatedURL) => {
    console.warn('[Electron] did-fail-load:', errorCode, errorDescription, validatedURL)
    if (!isDev && validatedURL && !validatedURL.includes('index.html')) {
      mainWindow.loadFile(path.join(__dirname, '../dist/index.html')).catch(() => {})
    }
  })

  if (isDev) {
    mainWindow.loadURL('http://localhost:5173')
  } else {
    mainWindow.loadFile(path.join(__dirname, '../dist/index.html')).catch((err) => {
      console.error('[Electron] Échec chargement UI dist/index.html:', err)
    })
  }

  mainWindow.on('closed', () => {
    mainWindow = null
  })
}

app.whenReady().then(() => {
  // 1. Ouvre la fenêtre INSTANTANÉMENT sans attendre le serveur
  createWindow()

  // 2. Démarre le backend local en tâche de fond sans bloquer l'affichage
  ensureBackendServer().catch((err) => {
    console.warn('[Electron] Info lancement backend:', err)
  })

  app.on('activate', () => {
    if (BrowserWindow.getAllWindows().length === 0) createWindow()
  })
})

app.on('before-quit', () => {
  stopBackendServer()
})

app.on('will-quit', () => {
  stopBackendServer()
})

app.on('window-all-closed', () => {
  stopBackendServer()
  if (process.platform !== 'darwin') {
    app.quit()
  }
})

process.on('SIGINT', () => {
  stopBackendServer()
  process.exit(0)
})

process.on('SIGTERM', () => {
  stopBackendServer()
  process.exit(0)
})

