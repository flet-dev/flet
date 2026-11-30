import assert from "node:assert/strict";
import { readFile } from "node:fs/promises";
import test from "node:test";
import vm from "node:vm";

const root = new URL("../../../../", import.meta.url);
const page = "https://editor.example/";
const runtime = "https://runtime.example/full/";
const archive = "https://packages.example/app.zip?v=1";
const transports = [
    "client/web/python.js",
    "sdk/python/templates/build/{{cookiecutter.out_dir}}/web/python.js",
];

for (const path of transports) {
    const script = new vm.Script(await readFile(new URL(path, root), "utf8"));
    function load(overrides = {}) {
        const context = vm.createContext({
            document: { URL: page, baseURI: page },
            flet: { entrypointBaseUrl: "/", pyodideUrl: runtime + "pyodide.mjs" },
            AbortController, URL, TextDecoder, ...overrides,
        });
        script.runInContext(context);
        return context;
    }

    test(path + " proxies only approved assets with credentialless, redirect-free GETs", async () => {
        const fetched = [];
        const wheel = "micropip-1-py3-none-any.whl";
        const context = load({ fetch: async (url, options) => {
            fetched.push(url);
            assert.equal(options.credentials, "omit");
            assert.equal(options.redirect, "error");
            return url.endsWith("pyodide-lock.json")
                ? Response.json({ packages: { micropip: { file_name: wheel } } })
                : new Response("asset");
        } });
        const init = { pyodideUrl: runtime + "pyodide.mjs", appPackageUrl: page + "host.zip",
            args: { app_package_url: archive } };
        const downloads = context._approvedDownloads(init, true);
        const proxy = (url) => context._proxyFetch(url, downloads);
        for (const url of [page + "host.zip", runtime + wheel, runtime + "other.json",
            archive + "2", "https://other.example/data", "https://pypi.org/account/"]) {
            assert.equal((await proxy(url)).refused, true, url);
        }
        assert.deepEqual(fetched, []);
        for (const url of [archive, runtime + "pyodide-lock.json", runtime + wheel,
            runtime + "pyodide.asm.wasm", runtime + "python_stdlib.zip",
            "https://pypi.org/pypi/flet/json", "https://files.pythonhosted.org/packages/ab/cd/flet.whl"]) {
            assert.equal((await proxy(url)).status, 200, url);
            assert.equal(fetched.at(-1), url);
        }

        // A nested guest cannot designate an archive, and an inline script
        // has no archive to fetch even when supplied by a trusted parent.
        for (const policy of [
            context._approvedDownloads(init, false),
            context._approvedDownloads({ ...init, args: { script: "" } }, true),
        ]) {
            for (const url of [archive, init.appPackageUrl]) {
                assert.equal((await context._proxyFetch(url, policy)).refused, true);
            }
        }
    });

    test(path + " keeps credentialed requests in the worker", async () => {
        const calls = [];
        const worker = {
            fetch: async (...args) => calls.push(args),
            addEventListener() {},
            postMessage() { assert.fail("credentialed request reached the host proxy"); },
        };
        vm.runInNewContext(vm.runInContext("_ISOLATED_PRELUDE", load()),
            { self: worker, Headers, Request });
        const request = new Request(archive, { credentials: "include" });
        await worker.fetch(request);
        await worker.fetch(archive, { credentials: "include" });
        assert.equal(calls[0][0], request);
        assert.equal(calls[1][1].credentials, "include");
    });

    test(path + " cancels startup while the worker script is downloading", async () => {
        let signal;
        const context = load({ fetch: (_url, options) => {
            signal = options.signal;
            return new Promise((_resolve, reject) =>
                signal.addEventListener("abort", () => reject(signal.reason)));
        } });
        const connection = context.jsConnect("app", {}, () => {}, { isolated: true });
        await context.jsDisconnect("app");
        await assert.rejects(connection, { name: "AbortError" });
        assert.ok(signal.aborted);
        assert.equal(vm.runInContext("_apps.app", context), undefined);
    });

    for (const stage of ["frame handshake", "Python initialization", "connected"]) {
        test(path + " cleans up at " + stage, async () => {
            let onMount;
            const mounted = new Promise((resolve) => { onMount = resolve; });
            const listeners = new Set();
            const sent = [];
            const frame = {
                style: {}, setAttribute() {},
                contentWindow: { postMessage: (data) => sent.push(data) },
                remove() { this.contentWindow = null; },
            };
            const context = load({
                document: { URL: page, baseURI: page, createElement: () => frame,
                    body: { appendChild: onMount } },
                fetch: async () => new Response("/* worker */"),
                addEventListener: (_name, listener) => listeners.add(listener),
                removeEventListener: (_name, listener) => listeners.delete(listener),
            });
            const connect = () => context.jsConnect("app", {}, () => {}, { isolated: true });
            const connection = connect();
            assert.equal(await mounted, frame);
            const [receive] = listeners;
            if (stage !== "frame handshake") {
                receive({ source: frame.contentWindow, data: { __fletReady: true } });
                assert.ok(sent[0].__fletStart);
            }
            if (stage === "connected") {
                receive({ source: frame.contentWindow, data: "initialized" });
                await connection;
            }
            await context.jsDisconnect("app");
            if (stage !== "connected") await assert.rejects(connection, { name: "AbortError" });
            assert.equal(listeners.size, 0);
            assert.equal(frame.contentWindow, null);
            assert.equal(vm.runInContext("_apps.app", context), undefined);
        });
    }
}
