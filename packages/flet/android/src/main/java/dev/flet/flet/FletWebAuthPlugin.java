package dev.flet.flet;

import android.app.Activity;
import android.content.ActivityNotFoundException;
import android.content.Context;
import android.content.Intent;
import android.content.pm.ApplicationInfo;
import android.content.pm.PackageManager;
import android.net.Uri;
import android.os.Bundle;
import android.util.Log;

import androidx.activity.ComponentActivity;
import androidx.activity.result.ActivityResultLauncher;
import androidx.annotation.NonNull;
import androidx.annotation.Nullable;
import androidx.browser.auth.AuthTabIntent;

import java.lang.ref.WeakReference;
import java.util.HashMap;
import java.util.Map;

import io.flutter.embedding.engine.plugins.FlutterPlugin;
import io.flutter.embedding.engine.plugins.activity.ActivityAware;
import io.flutter.embedding.engine.plugins.activity.ActivityPluginBinding;
import io.flutter.plugin.common.MethodCall;
import io.flutter.plugin.common.MethodChannel;
import io.flutter.plugin.common.MethodChannel.MethodCallHandler;
import io.flutter.plugin.common.MethodChannel.Result;

/**
 * Platform WebAuth: open a sign-in URL and return the redirect callback URL.
 * No OAuth protocol logic (PKCE/state/token) — that stays in Python.
 *
 * <p>Uses Chrome
 * <a href="https://developer.chrome.com/docs/android/custom-tabs/guide-auth-tab">Auth Tab</a>
 * when available (Chrome 137+), without pinning any browser package: otherwise
 * the intent falls back to a Custom Tab in the user's default browser.
 * OAuth still requires a redirect URI ({@code <scheme>://oauth_callback});
 * Auth Tab captures it without an intent-filter when Auth Tab is supported,
 * and the Custom Tab fallback returns through {@link WebAuthRedirectActivity}.
 */
public class FletWebAuthPlugin
    implements FlutterPlugin, MethodCallHandler, ActivityAware {

  private static final String CHANNEL = "dev.flet/web_auth";
  private static final String TAG = "FletWebAuth";

  /** Meta-data key written by `flet build` with the build-time scheme. */
  static final String CALLBACK_SCHEME_META_DATA = "dev.flet.web_auth.callback_scheme";

  @Nullable private static WeakReference<FletWebAuthPlugin> activePlugin;

  private MethodChannel channel;
  @Nullable private Context appContext;
  private Activity activity;
  private ActivityPluginBinding activityBinding;
  @Nullable private ActivityResultLauncher<Intent> authTabLauncher;
  @Nullable private PendingAuth pending;
  /**
   * Results still owed by tabs whose login was cancelled (a timeout, say):
   * such a tab reports once it has closed. Auth Tab results carry no request
   * ID, so the next ones to arrive are those tabs': they are dropped rather
   * than completing, or cancelling, a newer login.
   */
  private int staleResults;

  /**
   * Deliver a custom-scheme redirect to the pending authenticate call.
   * ({@link WebAuthRedirectActivity} may still deliver a custom-scheme hop
   * when Auth Tab falls back to a plain Custom Tab on older Chrome.)
   *
   * @return true when a pending call consumed the redirect (the caller may
   *     then bring the app to the foreground).
   */
  static boolean onRedirectUri(@NonNull Uri uri) {
    FletWebAuthPlugin plugin = activePlugin != null ? activePlugin.get() : null;
    if (plugin == null || plugin.pending == null) {
      return false;
    }
    // The redirect activity is exported, so any app can send it a URL with
    // our scheme. Only this login's redirect ends the wait; anything else is
    // ignored and the login goes on.
    if (!plugin.pending.matches(uri)) {
      Log.w(TAG, "Ignored a redirect that is not this login's");
      return false;
    }
    Map<String, Object> map = new HashMap<>();
    map.put("callback_url", uri.toString());
    plugin.finishPending(map);
    return true;
  }

  @Override
  public void onAttachedToEngine(@NonNull FlutterPluginBinding binding) {
    appContext = binding.getApplicationContext();
    channel = new MethodChannel(binding.getBinaryMessenger(), CHANNEL);
    channel.setMethodCallHandler(this);
    activePlugin = new WeakReference<>(this);
  }

  @Override
  public void onDetachedFromEngine(@NonNull FlutterPluginBinding binding) {
    if (channel != null) {
      channel.setMethodCallHandler(null);
      channel = null;
    }
    if (activePlugin != null && activePlugin.get() == this) {
      activePlugin = null;
    }
  }

  @Override
  public void onAttachedToActivity(@NonNull ActivityPluginBinding binding) {
    activityBinding = binding;
    activity = binding.getActivity();
    if (activity instanceof ComponentActivity) {
      authTabLauncher =
          AuthTabIntent.registerActivityResultLauncher(
              (ComponentActivity) activity, this::onAuthTabResult);
    }
    activePlugin = new WeakReference<>(this);
  }

  @Override
  public void onDetachedFromActivityForConfigChanges() {
    // A configuration change recreates the activity but the Flutter engine
    // (and the pending MethodChannel result) survives: keep any in-flight
    // login instead of cancelling it, and re-register the launcher on
    // reattach.
    teardownActivity(false);
  }

  @Override
  public void onReattachedToActivityForConfigChanges(@NonNull ActivityPluginBinding binding) {
    onAttachedToActivity(binding);
  }

  @Override
  public void onDetachedFromActivity() {
    teardownActivity(true);
  }

  /**
   * Forget the activity and its Auth Tab launcher, and with them every result
   * still owed; with {@code cancelPending}, fail the pending login as
   * {@code cancelled}.
   */
  private void teardownActivity(boolean cancelPending) {
    activityBinding = null;
    activity = null;
    if (authTabLauncher != null) {
      authTabLauncher.unregister();
      authTabLauncher = null;
    }
    // Its launcher is gone, and with it every result still owed.
    staleResults = 0;
    if (cancelPending && pending != null) {
      finishPending(errorMap("cancelled", "Activity detached during WebAuth."));
    }
  }

  @Override
  public void onMethodCall(@NonNull MethodCall call, @NonNull Result result) {
    if ("get_callback_scheme".equals(call.method)) {
      result.success(buildCallbackScheme());
      return;
    }
    if ("cancel".equals(call.method)) {
      if (pending != null) {
        // Its tab reports when it closes.
        staleResults++;
        finishPending(errorMap("cancelled", "WebAuth cancelled."));
        closeSignInTab();
      }
      result.success(null);
      return;
    }
    if (!"authenticate".equals(call.method)) {
      result.notImplemented();
      return;
    }
    if (activity == null) {
      result.success(errorMap("null_activity", "No Android activity for WebAuth."));
      return;
    }
    if (pending != null) {
      result.success(errorMap("concurrent_authenticate", "Another WebAuth call is in progress."));
      return;
    }

    Map<String, Object> args = call.arguments();
    try {
      String url = requireString(args, "url");
      String redirectUrl = requireString(args, "redirect_url");
      String scheme = (String) args.get("callback_scheme");
      if (scheme == null || scheme.isEmpty()) {
        Uri redirectUri = Uri.parse(redirectUrl);
        scheme = redirectUri.getScheme();
      }
      if (scheme == null || scheme.isEmpty()) {
        result.success(errorMap("invalid_redirect_url", "redirect_url must include a URI scheme."));
        return;
      }
      if (authTabLauncher == null) {
        result.success(
            errorMap(
                "auth_tab_unavailable",
                "WebAuth requires a ComponentActivity to register Auth Tab. "
                    + "Update Chrome to 137+ for Auth Tab support."));
        return;
      }

      boolean ephemeral = Boolean.TRUE.equals(args.get("ephemeral"));
      pending = new PendingAuth(result, scheme, Uri.parse(redirectUrl), stringMap(args.get("expect")));
      activePlugin = new WeakReference<>(this);

      AuthTabIntent.Builder builder = new AuthTabIntent.Builder();
      if (ephemeral) {
        builder.setEphemeralBrowsingEnabled(true);
      }
      AuthTabIntent authTabIntent = builder.build();
      if (staleResults > 0) {
        // A cancelled login's tab is still open: Android blocks closing it
        // while the app is in the background. Over it, this sign-in's result
        // would wait until the user closed it too.
        closeSignInTab();
      }
      // No browser package is pinned: Auth Tab is used when available and
      // the intent otherwise falls back to a Custom Tab in the user's
      // default browser.
      Log.i(TAG, "Launching AuthTabIntent (no browser package pinned)");
      authTabIntent.launch(authTabLauncher, Uri.parse(url), scheme);
    } catch (ActivityNotFoundException ex) {
      // No activity can handle the intent: there is no browser (or Custom
      // Tabs provider) on the device at all. Report it as its own error so
      // apps can prompt the user to install a browser instead of surfacing
      // the raw Android exception message.
      pending = null;
      result.success(
          errorMap(
              "no_browser",
              "No web browser is installed on this device. Install a browser "
                  + "such as Chrome and try again."));
    } catch (Exception ex) {
      pending = null;
      result.success(
          errorMap(
              "authenticate_failed",
              ex.getLocalizedMessage() != null ? ex.getLocalizedMessage() : ex.toString()));
    }
  }

  /** The callback scheme `flet build` wrote into the app manifest meta-data. */
  @NonNull
  private Map<String, Object> buildCallbackScheme() {
    Context context = activity != null ? activity : appContext;
    String scheme = null;
    if (context != null) {
      try {
        ApplicationInfo info =
            context
                .getPackageManager()
                .getApplicationInfo(
                    context.getPackageName(), PackageManager.GET_META_DATA);
        Bundle metaData = info.metaData;
        if (metaData != null) {
          scheme = metaData.getString(CALLBACK_SCHEME_META_DATA);
        }
      } catch (PackageManager.NameNotFoundException e) {
        Log.w(TAG, "Could not read WebAuth callback scheme meta-data", e);
      }
    }
    if (scheme == null || scheme.isEmpty()) {
      return errorMap(
          "callback_scheme_unavailable",
          "No WebAuth callback scheme was registered at build time.");
    }
    Map<String, Object> map = new HashMap<>();
    map.put("callback_scheme", scheme);
    return map;
  }

  /**
   * Close the sign-in tab of a login that ended without it (cancelled, or
   * timed out). The tab sits above the app's activity in the app's task:
   * bringing that activity back to the top finishes it, so the user returns
   * to the app, and the next sign-in's tab does not open over a stale one.
   */
  private void closeSignInTab() {
    if (activity == null) {
      return;
    }
    Intent intent = new Intent(activity, activity.getClass());
    intent.addFlags(Intent.FLAG_ACTIVITY_CLEAR_TOP | Intent.FLAG_ACTIVITY_SINGLE_TOP);
    try {
      activity.startActivity(intent);
    } catch (Exception e) {
      Log.w(TAG, "Could not close the sign-in tab", e);
    }
  }

  /**
   * Complete the pending login with an Auth Tab's result, or drop the result
   * when it belongs to a cancelled login's tab.
   */
  private void onAuthTabResult(AuthTabIntent.AuthResult authResult) {
    int code = authResult.resultCode;
    Uri resultUri = authResult.resultUri;
    // This login's own redirect is never stale. Anything else, while results
    // are owed, is a cancelled login's tab reporting late.
    boolean ours =
        code == AuthTabIntent.RESULT_OK
            && resultUri != null
            && pending != null
            && pending.matches(resultUri);
    if (!ours && staleResults > 0) {
      staleResults--;
      return;
    }
    if (pending == null) {
      return;
    }
    if (code == AuthTabIntent.RESULT_OK) {
      if (resultUri == null) {
        finishPending(errorMap("authenticate_failed", "Auth Tab returned no redirect URI."));
        return;
      }
      Map<String, Object> map = new HashMap<>();
      map.put("callback_url", resultUri.toString());
      finishPending(map);
      return;
    }
    if (code == AuthTabIntent.RESULT_CANCELED) {
      // The user closed the tab or pressed back. RESULT_CANCELED is what
      // both Auth Tab and its Custom Tab fallback return on dismissal, so
      // it always means user cancellation — Auth Tab support cannot be
      // inferred from it (a device with no browser at all fails earlier,
      // at launch, with `no_browser`).
      finishPending(errorMap("cancelled", "Authorization cancelled by user."));
      return;
    }
    finishPending(errorMap("authenticate_failed", "Auth Tab failed with result code " + code + "."));
  }

  /**
   * The non-empty string argument {@code key}.
   *
   * @throws IllegalArgumentException if it is missing, empty or not a string.
   */
  private static String requireString(Map<String, Object> args, String key) {
    Object value = args.get(key);
    if (!(value instanceof String) || ((String) value).isEmpty()) {
      throw new IllegalArgumentException("Missing authenticate argument: " + key);
    }
    return (String) value;
  }

  /** Complete the pending login, if any, with {@code payload}. */
  private void finishPending(Map<String, Object> payload) {
    PendingAuth current = pending;
    pending = null;
    if (current != null) {
      current.result.success(payload);
    }
  }

  /** A failed login's result: its error code and description. */
  private static Map<String, Object> errorMap(String error, String description) {
    Map<String, Object> map = new HashMap<>();
    map.put("error", error);
    map.put("error_description", description);
    return map;
  }

  /** The `expect` argument as strings; empty when absent. */
  @NonNull
  private static Map<String, String> stringMap(@Nullable Object value) {
    Map<String, String> map = new HashMap<>();
    if (value instanceof Map) {
      for (Map.Entry<?, ?> entry : ((Map<?, ?>) value).entrySet()) {
        if (entry.getKey() != null && entry.getValue() != null) {
          map.put(entry.getKey().toString(), entry.getValue().toString());
        }
      }
    }
    return map;
  }

  /** The login waiting for its redirect, and the Dart call to answer. */
  private static final class PendingAuth {
    final Result result;
    final String scheme;
    final Uri redirectUri;
    final Map<String, String> expect;

    PendingAuth(Result result, String scheme, Uri redirectUri, Map<String, String> expect) {
      this.result = result;
      this.scheme = scheme;
      this.redirectUri = redirectUri;
      this.expect = expect;
    }

    /**
     * Whether {@code uri} is this login's redirect: the redirect URL's scheme,
     * host, port and path, and every expected parameter, in the query or the
     * fragment. The same test as `matches_callback_url` in Python.
     */
    boolean matches(@NonNull Uri uri) {
      String uriScheme = uri.getScheme();
      if (uriScheme == null || !uriScheme.equalsIgnoreCase(scheme)) {
        return false;
      }
      if (!sameIgnoringCase(uri.getHost(), redirectUri.getHost())
          || uri.getPort() != redirectUri.getPort()
          || !orEmpty(uri.getPath()).equals(orEmpty(redirectUri.getPath()))) {
        return false;
      }
      Uri fragment = null;
      for (Map.Entry<String, String> entry : expect.entrySet()) {
        String value = uri.getQueryParameter(entry.getKey());
        if (value == null && uri.getEncodedFragment() != null) {
          if (fragment == null) {
            fragment = Uri.parse("flet://fragment/?" + uri.getEncodedFragment());
          }
          value = fragment.getQueryParameter(entry.getKey());
        }
        if (!entry.getValue().equals(value)) {
          return false;
        }
      }
      return true;
    }

    /** Whether {@code a} and {@code b} are equal, ignoring case; null is empty. */
    private static boolean sameIgnoringCase(@Nullable String a, @Nullable String b) {
      return orEmpty(a).equalsIgnoreCase(orEmpty(b));
    }

    /** {@code value}, or an empty string for null. */
    private static String orEmpty(@Nullable String value) {
      return value == null ? "" : value;
    }
  }
}
