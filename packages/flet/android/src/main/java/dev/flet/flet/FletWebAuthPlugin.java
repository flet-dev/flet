package dev.flet.flet;

import android.app.Activity;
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
import androidx.browser.customtabs.CustomTabsClient;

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
    String expectedScheme = plugin.pending.scheme;
    if (expectedScheme != null
        && uri.getScheme() != null
        && !expectedScheme.equalsIgnoreCase(uri.getScheme())) {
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

  private void teardownActivity(boolean cancelPending) {
    activityBinding = null;
    activity = null;
    if (authTabLauncher != null) {
      authTabLauncher.unregister();
      authTabLauncher = null;
    }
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
        finishPending(errorMap("cancelled", "WebAuth cancelled."));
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
      pending = new PendingAuth(result, scheme);
      activePlugin = new WeakReference<>(this);

      AuthTabIntent.Builder builder = new AuthTabIntent.Builder();
      if (ephemeral) {
        builder.setEphemeralBrowsingEnabled(true);
      }
      AuthTabIntent authTabIntent = builder.build();
      // No browser package is pinned: Auth Tab is used when available and
      // the intent otherwise falls back to a Custom Tab in the user's
      // default browser.
      Log.i(TAG, "Launching AuthTabIntent (no browser package pinned)");
      authTabIntent.launch(authTabLauncher, Uri.parse(url), scheme);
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

  private boolean isAuthTabSupported() {
    Context context = activity != null ? activity : appContext;
    if (context == null) {
      return false;
    }
    try {
      // Check the provider the unpinned intent would use (the default
      // Custom Tabs provider); isAuthTabSupported requires that package.
      String provider = CustomTabsClient.getPackageName(context, null);
      return provider != null && CustomTabsClient.isAuthTabSupported(context, provider);
    } catch (Exception e) {
      Log.w(TAG, "Could not determine Auth Tab support", e);
      return false;
    }
  }

  private void onAuthTabResult(AuthTabIntent.AuthResult authResult) {
    if (pending == null) {
      return;
    }
    int code = authResult.resultCode;
    if (code == AuthTabIntent.RESULT_OK) {
      Uri resultUri = authResult.resultUri;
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
      // Most cancellations are the user simply closing the tab; only claim
      // Auth Tab is unsupported when it actually is.
      if (isAuthTabSupported()) {
        finishPending(errorMap("cancelled", "Authorization cancelled."));
      } else {
        finishPending(
            errorMap(
                "cancelled",
                "Authorization cancelled. Auth Tab is not available on this "
                    + "device (it needs Chrome 137+); the sign-in page was "
                    + "opened in your default browser instead."));
      }
      return;
    }
    finishPending(errorMap("authenticate_failed", "Auth Tab failed with result code " + code + "."));
  }

  private static String requireString(Map<String, Object> args, String key) {
    Object value = args.get(key);
    if (!(value instanceof String) || ((String) value).isEmpty()) {
      throw new IllegalArgumentException("Missing authenticate argument: " + key);
    }
    return (String) value;
  }

  private void finishPending(Map<String, Object> payload) {
    PendingAuth current = pending;
    pending = null;
    if (current != null) {
      current.result.success(payload);
    }
  }

  private static Map<String, Object> errorMap(String error, String description) {
    Map<String, Object> map = new HashMap<>();
    map.put("error", error);
    map.put("error_description", description);
    return map;
  }

  private static final class PendingAuth {
    final Result result;
    final String scheme;

    PendingAuth(Result result, String scheme) {
      this.result = result;
      this.scheme = scheme;
    }
  }
}
