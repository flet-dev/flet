// Pyodide URL is injected per build by flet-web's patch_index.py
// (sets flet.pyodideUrl). Falls back to the local pyodide/ directory that
// flet build web / flet publish drop next to the page.
const _apps = Object.create(null);
let _documentUrl = document.URL;

// This method is called from Dart on backend.connect()
// dartOnMessage is called on backend.onMessage
// it accepts "data" of type JSUint8Array
// options.isolated runs the worker isolated from the page (FletBackend.isolated).
globalThis.jsConnect = async function (appId, args, dartOnMessage, options) {
    if (_apps[appId]) jsDisconnect(appId);
    const app = { controller: new AbortController() };
    const { signal } = app.controller;
    console.log(`Starting up Python worker: ${appId}, args: ${args}`);
    _apps[appId] = app;
    const workerUrl = (flet.entrypointBaseUrl.endsWith("/") ?
        flet.entrypointBaseUrl.slice(0, -1) : flet.entrypointBaseUrl) + "/python-worker.js";
    const isolated = !!(options && options.isolated);

    let init = {
        // `.mjs` is the ES-module variant. python-worker.js loads it via
        // dynamic `import()`. The legacy `.js` variant relied on
        // `importScripts`, which a module worker doesn't have.
        pyodideUrl: flet.pyodideUrl || "pyodide/pyodide.mjs",
        args: args,
        documentUrl: _documentUrl,
        appPackageUrl: flet.appPackageUrl,
        micropipIncludePre: flet.micropipIncludePre,
        pythonModuleName: flet.pythonModuleName,
        // FLET_APP_STORAGE_PREFIX: Flet's, beside `isolated`, not the host's args.
        storagePrefix: (options && options.storagePrefix) || ""
    };

    try {
        if (isolated) {
            init = _absoluteUrls(init);
            const response = await fetch(workerUrl, { signal });
            if (!response.ok) throw new Error(`Failed to load ${workerUrl}: HTTP ${response.status}`);
            const source = await response.text();
            signal.throwIfAborted();
            app.worker = _createIsolatedWorker(source, init, options.allowAppPackageProxy, signal);
        } else {
            // Pyodide >= 0.29 requires a module worker.
            app.worker = new Worker(workerUrl, { type: "module" });
        }

        await new Promise((resolve, reject) => {
            app.cancelStartup = reject;
            app.worker.onmessage = ({ data }) => {
                if (typeof data !== "string") {
                    dartOnMessage(data);
                } else if (data === "initialized") {
                    resolve();
                } else {
                    reject(data);
                }
            };
            if (!isolated) app.worker.postMessage(init);
        });
        console.log(`Python worker initialized: ${appId}`);
    } catch (error) {
        if (_apps[appId] === app) jsDisconnect(appId);
        throw error;
    } finally {
        delete app.cancelStartup;
    }
}

// Called from Dart on backend.send
// data is a message serialized to JSUint8Array
globalThis.jsSend = async function (appId, data) {
    if (appId in _apps) {
        const app = _apps[appId];
        // Transfer the converted array's actual buffer. On Wasm, converting
        // the Dart packet's buffer separately would produce a different copy.
        // The sender must not access data after this call.
        app.worker?.postMessage(data, [data.buffer]);
    }
}

// Called from Dart on channel.disconnect
globalThis.jsDisconnect = async function (appId) {
    if (appId in _apps) {
        console.log(`Terminating Python worker: ${appId}`);
        const app = _apps[appId];
        delete _apps[appId];
        app.controller.abort();
        app.cancelStartup?.(app.controller.signal.reason);
        app.worker?.terminate();
    }
}

// --- Isolated workers ------------------------------------------------------
//
// An isolated app's Python runs in a worker inside a hidden
// `<iframe sandbox="allow-scripts">` without `allow-same-origin`, so the
// worker has an opaque origin, separate from the page's storage and blob URLs.
// Direct network requests follow browser CORS and cross-site cookie rules.
//
// - A module worker made from a `blob:` URL doesn't start inside a sandboxed
//   frame, so it's a classic one: the host fetches python-worker.js as text
//   (same origin) and the relay starts it from a blob, after _ISOLATED_PRELUDE.
// - An opaque origin gets a fresh HTTP cache partition each time, so approved
//   downloads (Pyodide, wheels, the app package) go through the host (the
//   fetch proxy), from and into the page's cache.

// Runs in the isolated worker before python-worker.js.
const _ISOLATED_PRELUDE = `
// Pyodide refuses a worker that has importScripts, as a classic one does.
self.importScripts = undefined;
(() => {
    const realFetch = self.fetch.bind(self);
    const pending = new Map();
    let nextId = 0;
    // Plain downloads go through the page; anything with a method, body or
    // headers of its own (an API call) goes out from here, as this origin.
    self.fetch = (input, init) => {
        const request = input instanceof Request ? input : null;
        const url = request ? request.url : String(input);
        const method = ((init && init.method) || (request && request.method) || "GET").toUpperCase();
        const headers = new Headers((init && init.headers) || (request && request.headers) || undefined);
        const credentials = init?.credentials ?? request?.credentials;
        if (credentials === "include" || method !== "GET" || (init && init.body) || [...headers].length > 0 || !/^https?:/i.test(url)) {
            return realFetch(input, init);
        }
        const id = ++nextId;
        return new Promise((resolve, reject) => {
            pending.set(id, { resolve, reject, input, init });
            self.postMessage({ __fletFetch: { id, url } });
        });
    };
    self.addEventListener("message", (event) => {
        const reply = event.data && event.data.__fletFetched;
        if (!reply) return;
        event.stopImmediatePropagation();
        const p = pending.get(reply.id);
        pending.delete(reply.id);
        if (!p) return;
        if (reply.refused) {
            // The page won't fetch it for us: fetch it as this origin.
            realFetch(p.input, p.init).then(p.resolve, p.reject);
        } else if (reply.error) {
            p.reject(new TypeError(reply.error));
        } else {
            const noBody = [101, 204, 205, 304].includes(reply.status);
            p.resolve(new Response(noBody ? null : reply.body,
                { status: reply.status, statusText: reply.statusText, headers: reply.headers }));
        }
    });
})();
`;

// The sandboxed frame's page: starts the worker and relays messages both ways.
const _ISOLATED_RELAY = `<!doctype html><script>
    let worker = null;
    function transfer(data) {
        if (data instanceof Uint8Array) return [data.buffer];
        if (data && data.__fletFetched && data.__fletFetched.body) return [data.__fletFetched.body];
        return [];
    }
    addEventListener("message", (event) => {
        if (event.source !== parent) return;
        const data = event.data;
        if (worker === null) {
            if (!data || !data.__fletStart) return;
            const url = URL.createObjectURL(new Blob([data.__fletStart.source], { type: "text/javascript" }));
            worker = new Worker(url);
            worker.onmessage = (m) => parent.postMessage(m.data, "*", transfer(m.data));
            worker.onerror = (e) => {
                e.preventDefault();
                parent.postMessage(String(e.message || "The Python worker failed to start."), "*");
            };
            worker.postMessage(data.__fletStart.init);
            return;
        }
        worker.postMessage(data, transfer(data));
    });
    parent.postMessage({ __fletReady: true }, "*");
<\/script>`;

// The relay sends init when ready. Return a terminable handle immediately.
function _createIsolatedWorker(source, init, allowAppPackageProxy, signal) {
    const downloads = _approvedDownloads(init, allowAppPackageProxy);
    const frame = document.createElement("iframe");
    frame.setAttribute("sandbox", "allow-scripts");
    frame.setAttribute("aria-hidden", "true");
    frame.tabIndex = -1;
    frame.style.display = "none";
    frame.srcdoc = _ISOLATED_RELAY;

    const worker = {
        onmessage: null,
        postMessage(data, transfer) {
            frame.contentWindow?.postMessage(data, "*", transfer || []);
        },
        terminate() {
            removeEventListener("message", onMessage);
            frame.remove();
        },
    };
    function onMessage(event) {
        // Only our frame; its origin is opaque ("null"), so check the source.
        if (event.source !== frame.contentWindow) return;
        const data = event.data;
        if (data && data.__fletReady) {
            if (source === null) return;
            worker.postMessage({ __fletStart: { source: _ISOLATED_PRELUDE + source, init } });
            source = null;
        } else if (data && data.__fletFetch) {
            _proxyFetch(data.__fletFetch.url, downloads, signal).then((reply) =>
                worker.postMessage({ __fletFetched: { id: data.__fletFetch.id, ...reply } },
                    reply.body ? [reply.body] : []));
        } else if (worker.onmessage) {
            worker.onmessage({ data });
        }
    }
    addEventListener("message", onMessage);
    document.body.appendChild(frame);
    return worker;
}

// Only the page decides which downloads can use its origin and HTTP cache.
async function _proxyFetch(url, downloads, signal) {
    let u;
    try {
        u = new URL(url);
    } catch (e) {
        return { refused: true };
    }
    if (!["https:", "http:"].includes(u.protocol) || u.username || u.password ||
        !(downloads.urls.has(u.href) || _isPublicPyPiDownload(u))) {
        return { refused: true };
    }
    try {
        const r = await fetch(u.href, { credentials: "omit", redirect: "error", signal });
        const body = await r.arrayBuffer();
        if (r.ok && u.href === downloads.lockfile) {
            // Authorize only wheels named by the configured runtime's lockfile.
            const lock = JSON.parse(new TextDecoder().decode(body));
            for (const { file_name } of Object.values(lock.packages)) {
                if (typeof file_name === "string" && /^[\w.+-]+\.whl$/.test(file_name)) {
                    downloads.urls.add(new URL(file_name, u).href);
                }
            }
        }
        return { status: r.status, statusText: r.statusText, headers: [...r.headers], body };
    } catch (e) {
        return { error: String(e) };
    }
}

// An isolated worker runs from a blob: URLs it gets must be absolute.
function _absoluteUrls(init) {
    const abs = (url) => url ? new URL(url, document.baseURI).href : url;
    const args = Object.assign({}, init.args || {});
    if (args.app_package_url) args.app_package_url = abs(args.app_package_url);
    return Object.assign({}, init, {
        pyodideUrl: abs(init.pyodideUrl),
        appPackageUrl: abs(init.appPackageUrl),
        args: args,
    });
}

// App arguments are trusted only when supplied by a non-isolated host.
// A nested isolated app can still download its archive using its own origin.
function _approvedDownloads(init, allowAppPackageProxy) {
    const runtime = init.pyodideUrl;
    const lockfile = new URL("pyodide-lock.json", runtime).href;
    const urls = new Set([
        lockfile,
        new URL("pyodide.asm.wasm", runtime).href,
        new URL("python_stdlib.zip", runtime).href,
    ]);
    // python-worker.js uses the adjacent precompiled stdlib on the official CDN.
    if (/^https:\/\/cdn\.jsdelivr\.net\/pyodide\/v[^/]+\/full\/pyodide\.mjs$/.test(runtime)) {
        urls.add(new URL("../pyc/python_stdlib.zip", runtime).href);
    }
    if (allowAppPackageProxy && !("script" in init.args)) {
        const archive = init.args.app_package_url || init.appPackageUrl;
        if (archive) urls.add(archive);
    }
    return { urls, lockfile };
}

// Public PyPI package metadata and wheel files used by micropip.
function _isPublicPyPiDownload(url) {
    if (url.search || url.hash) return false;
    if (url.origin === "https://pypi.org") {
        return /^\/pypi\/[\w.-]+(?:\/[\w.+!-]+)?\/json$/.test(url.pathname);
    }
    return url.origin === "https://files.pythonhosted.org" &&
        /^\/packages\/(?:[\w-]+\/)+[\w.+-]+\.whl$/.test(url.pathname);
}
