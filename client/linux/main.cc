#include "my_application.h"

// The Flutter engine reads optional appearance settings from the XDG desktop
// portal at startup. For each one the portal backend does not provide, it logs
// a domain-less critical, "Failed to read XDG desktop portal settings:
// GDBus.Error:org.freedesktop.portal.Error.NotFound: ...", and uses the
// setting's default. Log exactly that message at debug level, the level the
// engine uses when no portal is running, so it is hidden unless
// `G_MESSAGES_DEBUG` enables it. The D-Bus error name is matched where GDBus
// puts it, before the error's description, so another portal error that
// mentions `NotFound` in its description stays a critical. Every other message
// passes through unchanged.
static void portal_settings_log_handler(const gchar* log_domain,
                                        GLogLevelFlags log_level,
                                        const gchar* message,
                                        gpointer user_data) {
  if (message != nullptr &&
      g_str_has_prefix(message,
                       "Failed to read XDG desktop portal settings: "
                       "GDBus.Error:org.freedesktop.portal.Error.NotFound:")) {
    log_level = G_LOG_LEVEL_DEBUG;
  }
  g_log_default_handler(log_domain, log_level, message, user_data);
}

int main(int argc, char** argv) {
  g_log_set_handler(nullptr, G_LOG_LEVEL_CRITICAL, portal_settings_log_handler,
                    nullptr);
  g_autoptr(MyApplication) app = my_application_new();
  return g_application_run(G_APPLICATION(app), argc, argv);
}
