import os
import plistlib
import shutil
import subprocess
import tempfile
from pathlib import Path
from typing import Any, Optional

from PyInstaller.building.icon import normalize_icon_type

import flet_cli.__pyinstaller.config as hook_config


def update_flet_view_icon(app_path: str, icon_path: str) -> None:
    """
    Replace app icon in a macOS app bundle and update Info.plist metadata.

    Args:
        app_path: Path to app bundle directory.
        icon_path: Path to source icon file.
    """

    hook_config.log_progress("Updating Flet View icon", app_path, icon_path)

    icon_file = "AppIcon.icns"

    # normalize icon
    normalized_icon_path = normalize_icon_type(
        icon_path, ("icns",), "icns", os.getcwd()
    )

    # patch icon
    hook_config.log_progress("Copying icons from", normalized_icon_path)
    shutil.copy(
        normalized_icon_path,
        os.path.join(app_path, "Contents", "Resources", icon_file),
    )

    # update icon file name
    pl = __load_info_plist(app_path)
    pl["CFBundleIconFile"] = icon_file
    del pl["CFBundleIconName"]
    __save_info_plist(app_path, pl)


def update_flet_view_version_info(
    app_path: str,
    bundle_id: Optional[str],
    product_name: Optional[str],
    product_version: Optional[str],
    copyright: Optional[str],
) -> str:
    """
    Update selected Info.plist metadata fields in a macOS app bundle.

    Args:
        app_path: Path to app bundle directory.
        bundle_id: Optional bundle identifier override.
        product_name: Optional display/bundle name override.
        product_version: Optional version string.
        copyright: Optional copyright text.

    Returns:
        Final app bundle path (may change when app bundle is renamed).
    """

    hook_config.log_progress("Updating Flet View plist", app_path)

    pl = __load_info_plist(app_path)

    if bundle_id:
        pl["CFBundleIdentifier"] = bundle_id
    if product_name:
        pl["CFBundleName"] = product_name
        pl["CFBundleDisplayName"] = product_name

        # rename app bundle
        new_app_path = os.path.join(Path(app_path).parent, f"{product_name}.app")
        os.rename(app_path, new_app_path)
        app_path = new_app_path
    if product_version:
        pl["CFBundleShortVersionString"] = product_version
    if copyright:
        pl["NSHumanReadableCopyright"] = copyright

    __save_info_plist(app_path, pl)

    return app_path


GET_TASK_ALLOW = "com.apple.security.get-task-allow"
"""The entitlement that lets a debugger attach, removed from a packed client."""


def sign_app_bundle(app_path: str) -> None:
    """
    Ad-hoc code-sign a macOS app bundle, after its icon or metadata changed.

    The new signature keeps the bundle's entitlements, such as the file access
    that `FilePicker` needs in Flet's desktop client, except
    `com.apple.security.get-task-allow`, which would let a debugger attach to the
    distributed app. Code nested in the bundle keeps its own entitlements.

    Args:
        app_path: Path to app bundle directory.

    Raises:
        SystemError: If `codesign` fails.
    """

    hook_config.log_progress(f"Signing file {app_path}")
    entitlements = __read_entitlements(app_path)
    __codesign(app_path, "--deep", "--preserve-metadata=entitlements")
    if GET_TASK_ALLOW in entitlements:
        del entitlements[GET_TASK_ALLOW]
        with tempfile.TemporaryDirectory() as temp_dir:
            entitlements_path = os.path.join(temp_dir, "entitlements.plist")
            with open(entitlements_path, "wb") as fp:
                plistlib.dump(entitlements, fp)
            # Only the bundle itself is signed again: --deep would give the
            # entitlements to every framework in it.
            __codesign(app_path, "--entitlements", entitlements_path)


def __read_entitlements(app_path: str) -> dict[str, Any]:
    """
    Return the entitlements in the signature of a macOS app bundle.

    Args:
        app_path: Path to app bundle directory.

    Returns:
        The entitlements, or an empty dict for an unsigned bundle or one without
            entitlements.
    """

    p = subprocess.run(
        ["codesign", "-d", "--entitlements", "-", "--xml", app_path],
        stdout=subprocess.PIPE,
        stderr=subprocess.DEVNULL,
    )
    if p.returncode or not p.stdout.strip():
        return {}
    return plistlib.loads(p.stdout)


def __codesign(app_path: str, *options: str) -> None:
    """
    Ad-hoc sign `app_path` with `codesign`, replacing its signature.

    Args:
        app_path: Path to the code to sign.
        *options: Extra `codesign` options.

    Raises:
        SystemError: If `codesign` fails.
    """

    cmd_args = [
        "codesign",
        "-s",
        "-",
        "--force",
        "--all-architectures",
        "--timestamp",
        *options,
        app_path,
    ]
    p = subprocess.run(
        cmd_args,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
    )
    if p.returncode:
        raise SystemError(
            f"codesign command ({cmd_args}) failed with "
            f"error code {p.returncode}!\noutput: {p.stdout}"
        )


def __load_info_plist(app_path: str) -> dict[str, Any]:
    """
    Load Info.plist content from a macOS app bundle.
    """

    with open(__get_plist_path(app_path), "rb") as fp:
        return plistlib.load(fp)


def __save_info_plist(app_path: str, pl: dict[str, Any]) -> None:
    """
    Save Info.plist content to a macOS app bundle.

    Args:
        app_path: Path to app bundle directory.
        pl: Parsed plist dictionary to persist.
    """

    with open(__get_plist_path(app_path), "wb") as fp:
        plistlib.dump(pl, fp)


def __get_plist_path(app_path: str) -> str:
    """
    Return path to `Info.plist` inside a macOS app bundle.
    """

    return os.path.join(app_path, "Contents", "Info.plist")
