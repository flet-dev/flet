"""get_package_web_dir resolves packaged assets or a local Flutter web build."""

from pathlib import Path

import flet_web


def test_env_flet_web_path_wins(monkeypatch, tmp_path):
    monkeypatch.setenv("FLET_WEB_PATH", str(tmp_path))
    assert flet_web.get_package_web_dir() == str(tmp_path)


def test_stub_package_web_prefers_repo_client_build(monkeypatch, tmp_path):
    monkeypatch.delenv("FLET_WEB_PATH", raising=False)
    (tmp_path / ".git").mkdir()
    client_web = tmp_path / "client" / "build" / "web"
    client_web.mkdir(parents=True)
    (client_web / "index.html").write_text("<html></html>", encoding="utf-8")
    (client_web / "main.dart.js").write_text("// dart", encoding="utf-8")

    fake_pkg = (
        tmp_path
        / "sdk"
        / "python"
        / "packages"
        / "flet-web"
        / "src"
        / "flet_web"
    )
    fake_pkg.mkdir(parents=True)
    (fake_pkg / "__init__.py").write_text("# stub\n", encoding="utf-8")
    stub_web = fake_pkg / "web"
    stub_web.mkdir()
    (stub_web / "index.html").write_text("<html>stub</html>", encoding="utf-8")

    monkeypatch.setattr(flet_web, "__file__", str(fake_pkg / "__init__.py"))
    assert Path(flet_web.get_package_web_dir()).resolve() == client_web.resolve()


def test_complete_package_web_used_without_repo(monkeypatch, tmp_path):
    monkeypatch.delenv("FLET_WEB_PATH", raising=False)
    fake_pkg = tmp_path / "flet_web"
    fake_pkg.mkdir()
    (fake_pkg / "__init__.py").write_text("#\n", encoding="utf-8")
    web = fake_pkg / "web"
    web.mkdir()
    (web / "index.html").write_text("<html></html>", encoding="utf-8")
    (web / "main.dart.js").write_text("// dart", encoding="utf-8")

    monkeypatch.setattr(flet_web, "__file__", str(fake_pkg / "__init__.py"))
    assert Path(flet_web.get_package_web_dir()).resolve() == web.resolve()
