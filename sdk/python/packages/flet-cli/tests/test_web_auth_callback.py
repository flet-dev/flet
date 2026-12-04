"""WebAuth callback scheme resolution (one bundle-id derivation) and templates."""

from __future__ import annotations

from pathlib import Path

import pytest

from flet_cli.utils.web_auth_callback import (
    callback_scheme_from_bundle_id,
    resolve_web_auth_callback_scheme,
    resolve_web_auth_callback_scheme_info,
    validate_callback_scheme,
)


def test_cli_scheme_wins():
    scheme = resolve_web_auth_callback_scheme(
        cli_scheme="Com.Example.Auth",
        get_pyproject=lambda key: None,
        bundle_id="com.example.ignored",
    )
    assert scheme == "com.example.auth"


def test_cli_scheme_invalid_is_rejected_not_rewritten():
    with pytest.raises(ValueError, match="Invalid WebAuth callback scheme"):
        resolve_web_auth_callback_scheme(
            cli_scheme="com.example.my_app.auth",
            get_pyproject=lambda key: None,
            bundle_id="com.example.app",
        )


def test_pyproject_web_auth_key():
    values = {"tool.flet.web_auth.callback_scheme": "Com.Example.MyApp.Auth"}
    scheme = resolve_web_auth_callback_scheme(
        cli_scheme=None,
        get_pyproject=lambda key: values.get(key),
        bundle_id="com.example.ignored",
    )
    assert scheme == "com.example.myapp.auth"


def test_pyproject_scheme_invalid_is_rejected():
    values = {"tool.flet.web_auth.callback_scheme": "1bad.auth"}
    with pytest.raises(ValueError, match="Invalid WebAuth callback scheme"):
        resolve_web_auth_callback_scheme(
            cli_scheme=None,
            get_pyproject=lambda key: values.get(key),
            bundle_id="com.example.app",
        )


def test_default_from_derived_bundle_id_sanitizes_underscores():
    resolved = callback_scheme_from_bundle_id("com.example.my_app")
    assert resolved.scheme == "com.example.my-app.auth"
    assert "bundle id" in resolved.source


def test_resolve_default_uses_passed_bundle_id_only():
    # No pyproject bundle_id/org/project keys are consulted for the default:
    # the bundle id derived for applicationId is the single source of truth.
    values = {
        "tool.flet.bundle_id": "com.wrong.frompyproject",
        "tool.flet.org": "com.wrong",
        "project.name": "wrong-name",
    }
    scheme = resolve_web_auth_callback_scheme(
        cli_scheme=None,
        get_pyproject=lambda key: values.get(key),
        bundle_id="com.example.my_app",
    )
    assert scheme == "com.example.my-app.auth"


def test_no_bundle_id_means_no_default():
    resolved = resolve_web_auth_callback_scheme_info(
        cli_scheme=None,
        get_pyproject=lambda key: None,
        bundle_id=None,
    )
    assert resolved.scheme is None


def test_unsanitizable_bundle_id_raises():
    with pytest.raises(ValueError, match="cannot be sanitized"):
        callback_scheme_from_bundle_id("123.---")


def test_platform_specific_overrides_shared():
    values = {
        "tool.flet.android.web_auth.callback_scheme": "android-scheme",
        "tool.flet.web_auth.callback_scheme": "shared-scheme",
    }
    assert (
        resolve_web_auth_callback_scheme(
            cli_scheme=None,
            get_pyproject=lambda key: values.get(key),
            config_platform="android",
            bundle_id="com.example.app",
        )
        == "android-scheme"
    )


def test_validate_callback_scheme():
    assert validate_callback_scheme("Com.Example.App.Auth") == "com.example.app.auth"
    assert validate_callback_scheme("com.example.my_app.auth") is None
    assert validate_callback_scheme("1com.example.auth") is None
    assert validate_callback_scheme("") is None
    assert validate_callback_scheme(None) is None


def _render_template(rel_path: str, web_auth_scheme) -> str:
    from jinja2 import Environment, StrictUndefined

    template = Path(__file__).resolve().parents[3] / "templates/build" / rel_path
    env = Environment(undefined=StrictUndefined)
    env.globals["get_pyproject"] = {}.get
    return env.from_string(template.read_text(encoding="utf-8")).render(
        cookiecutter={
            "org_name_2": "com.example",
            "package_name": "example",
            "split_per_abi": False,
            "_options": {
                "android_compile_options": {},
                "android_gradle_dependencies": "",
                "android_legacy_packaging": False,
                "android_excluded_abis": [],
                "android_signing": False,
                "target_arch": [],
                "android_permissions": {},
                "android_features": {},
                "android_application_attributes": {},
                "android_meta_data": {},
                "deep_linking": {"scheme": None, "host": None},
                "android_activity": {"intent_filters": []},
                "android_providers": {},
                "android_receivers": {},
                "android_services": {},
                "android_queries": {
                    "packages": [],
                    "intents": [],
                    "providers": [],
                },
                "web_auth": {"callback_scheme": web_auth_scheme},
            },
        }
    )


_MANIFEST = "{{cookiecutter.out_dir}}/android/app/src/main/AndroidManifest.xml"
_GRADLE = "{{cookiecutter.out_dir}}/android/app/build.gradle.kts"


def test_android_manifest_template_renders_literal_scheme():
    rendered = _render_template(_MANIFEST, "com.example.my-app.auth")
    assert "dev.flet.flet.WebAuthRedirectActivity" in rendered
    assert 'android:scheme="com.example.my-app.auth"' in rendered
    assert 'android:host="oauth_callback"' in rendered
    # Build-time scheme for the runtime contract (Milestone C)
    assert (
        '<meta-data android:name="dev.flet.web_auth.callback_scheme" '
        'android:value="com.example.my-app.auth" />'
    ) in rendered
    assert "${webAuthCallbackScheme}" not in rendered


def test_android_manifest_template_omits_webauth_when_no_scheme():
    rendered = _render_template(_MANIFEST, None)
    assert "WebAuthRedirectActivity" not in rendered
    assert "dev.flet.web_auth.callback_scheme" not in rendered


def test_android_gradle_template_has_no_webauth_placeholder():
    rendered = _render_template(_GRADLE, "com.flet.webauth.auth")
    assert "webAuthCallbackScheme" not in rendered


def test_info_plist_carries_webauth_scheme_on_ios_only():
    from types import SimpleNamespace

    from flet_cli.commands.build_base import BaseBuildCommand

    def fake_self(config_platform):
        return SimpleNamespace(
            config_platform=config_platform,
            package_platform="iOS" if config_platform == "ios" else "Darwin",
            options=SimpleNamespace(info_plist=[]),
            get_pyproject=lambda key: None,
            resolve_permissions=lambda: [],
            cleanup=lambda *a, **k: (_ for _ in ()).throw(AssertionError(a)),
        )

    ios = BaseBuildCommand.get_info_plist(
        fake_self("ios"),
        impeller=True,
        web_auth_callback_scheme="com.example.my-app.auth",
    )
    assert ios["FletWebAuthCallbackScheme"] == "com.example.my-app.auth"
    assert "CFBundleURLTypes" not in ios

    macos = BaseBuildCommand.get_info_plist(
        fake_self("macos"),
        impeller=True,
        web_auth_callback_scheme="com.example.my-app.auth",
    )
    assert "FletWebAuthCallbackScheme" not in macos


def test_plugin_manifest_has_no_webauth_activity_or_placeholder():
    manifest = (
        Path(__file__).resolve().parents[5]
        / "packages/flet/android/src/main/AndroidManifest.xml"
    )
    text = manifest.read_text(encoding="utf-8")
    assert "WebAuthRedirectActivity" not in text
    assert "${webAuthCallbackScheme}" not in text


class TestTurningTheSchemeOff:
    """`callback_scheme = false` and `--no-web-auth-callback-scheme`."""

    @staticmethod
    def _resolve(values=None, *, cli_scheme=None, config_platform="android"):
        """Resolves the scheme for `values` as the `pyproject.toml` settings."""
        values = values or {}
        return resolve_web_auth_callback_scheme_info(
            cli_scheme=cli_scheme,
            get_pyproject=lambda key: values.get(key),
            config_platform=config_platform,
            bundle_id="com.example.app",
        )

    def test_shared_false_gives_no_scheme(self):
        """`[tool.flet.web_auth] callback_scheme = false` turns off the default."""
        resolved = self._resolve({"tool.flet.web_auth.callback_scheme": False})
        assert resolved.scheme is None
        assert resolved.source == "tool.flet.web_auth.callback_scheme"

    def test_platform_false_overrides_a_shared_scheme(self):
        """A platform's `false` wins over a shared scheme."""
        resolved = self._resolve(
            {
                "tool.flet.android.web_auth.callback_scheme": False,
                "tool.flet.web_auth.callback_scheme": "shared-scheme",
            }
        )
        assert resolved.scheme is None

    def test_platform_true_overrides_a_shared_false(self):
        """A platform's `true` brings back the default over a shared `false`."""
        resolved = self._resolve(
            {
                "tool.flet.android.web_auth.callback_scheme": True,
                "tool.flet.web_auth.callback_scheme": False,
            }
        )
        assert resolved.scheme == "com.example.app.auth"

    def test_another_platforms_false_does_not_apply(self):
        """`false` under `[tool.flet.ios.web_auth]` leaves an Android build alone."""
        resolved = self._resolve({"tool.flet.ios.web_auth.callback_scheme": False})
        assert resolved.scheme == "com.example.app.auth"

    def test_cli_flag_overrides_a_configured_scheme(self):
        """`--no-web-auth-callback-scheme` wins over `pyproject.toml`."""
        resolved = self._resolve(
            {"tool.flet.web_auth.callback_scheme": "shared-scheme"}, cli_scheme=False
        )
        assert resolved.scheme is None
        assert "--no-web-auth-callback-scheme" in resolved.source

    def test_cli_scheme_overrides_a_configured_false(self):
        """`--web-auth-callback-scheme` wins over `callback_scheme = false`."""
        resolved = self._resolve(
            {"tool.flet.web_auth.callback_scheme": False}, cli_scheme="cli-scheme"
        )
        assert resolved.scheme == "cli-scheme"

    def test_build_passes_the_cli_flag(self):
        """`flet build --no-web-auth-callback-scheme` resolves to no scheme."""
        from types import SimpleNamespace

        from flet_cli.commands.build_base import BaseBuildCommand

        fake_self = SimpleNamespace(
            options=SimpleNamespace(
                no_web_auth_callback_scheme=True, web_auth_callback_scheme=None
            ),
            get_pyproject=lambda key: None,
            config_platform="android",
        )
        resolved = BaseBuildCommand._resolve_web_auth_scheme_info(
            fake_self, bundle_id="com.example.app"
        )
        assert resolved.scheme is None
