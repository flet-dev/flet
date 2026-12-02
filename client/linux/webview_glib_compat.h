// webview_all_linux uses these constants, which GLib only has since 2.74.
// Ubuntu 22.04 ships GLib 2.72, where their value is a plain zero.
#ifndef WEBVIEW_GLIB_COMPAT_H_
#define WEBVIEW_GLIB_COMPAT_H_

#include <glib-object.h>

#if !GLIB_CHECK_VERSION(2, 74, 0)
#define G_REGEX_DEFAULT (static_cast<GRegexCompileFlags>(0))
#define G_REGEX_MATCH_DEFAULT (static_cast<GRegexMatchFlags>(0))
#define G_CONNECT_DEFAULT (static_cast<GConnectFlags>(0))
#endif

#endif  // WEBVIEW_GLIB_COMPAT_H_
