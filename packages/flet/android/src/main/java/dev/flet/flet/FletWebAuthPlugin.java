package dev.flet.flet;

import android.app.Activity;
import android.content.Intent;
import android.content.pm.PackageManager;
import android.net.Uri;
import android.util.Log;

import androidx.activity.ComponentActivity;
import androidx.activity.result.ActivityResultLauncher;
import androidx.annotation.NonNull;
import androidx.annotation.Nullable;
import androidx.browser.auth.AuthTabIntent;

import java.lang.ref.WeakReference;
import java.util.Arrays;
import java.util.HashMap;
import java.util.List;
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
 * <p>Always uses Chrome
 * <a href="https://developer.chrome.com/docs/android/custom-tabs/guide-auth-tab">Auth Tab</a>
 * when a launcher is available (Chrome 137+). Per Chrome docs, AuthTabIntent
 * falls back to a Custom Tab automatically on older browsers. OAuth still requires a
 * redirect URI ({@code <scheme>://oauth_callback}); Auth Tab captures it without an
 * intent-filter when Auth Tab is supported.
 */
public class FletWebAuthPlugin
    implements FlutterPlugin, MethodCallHandler, ActivityAware {

  private static final String CHANNEL = "dev.flet/web_auth";
  private static final String TAG = "FletWebAuth";

  private static final List<String> CHROME_PACKAGES =
      Arrays.asList(
          "com.android.chrome",
          "com.chrome.beta",
          "com.chrome.dev",
          "com.chrome.canary",
          "com.google.android.apps.chrome");

  @Nullable private static WeakReference<FletWebAuthPlugin> activePlugin;

  private MethodChannel channel;
  private Activity activity;
  private ActivityPluginBinding activityBinding;
  @Nullable private ActivityResultLauncher<Intent> authTabLauncher;
  @Nullable private PendingAuth pending;

  /**
   * Optional: {@link WebAuthRedirectActivity} may still deliver a custom-scheme
   * hop when Auth Tab falls back to a plain Custom Tab on older Chrome.
   */
  static void onRedirectUri(@NonNull Uri uri) {
    FletWebAuthPlugin plugin = activePlugin != null ? activePlugin.get() : null;
    if (plugin == null || plugin.pending == null) {
      return;
    }
    String expectedScheme = plugin.pending.scheme;
    if (expectedScheme != null
        && uri.getScheme() != null
        && !expectedScheme.equalsIgnoreCase(uri.getScheme())) {
      return;
    }
    Map<String, Object> map = new HashMap<>();
    map.put("callback_url", uri.toString());
    plugin.finishPending(map);
  }

  @Override
  public void onAttachedToEngine(@NonNull FlutterPluginBinding binding) {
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
    teardownActivity();
  }

  @Override
  public void onReattachedToActivityForConfigChanges(@NonNull ActivityPluginBinding binding) {
    onAttachedToActivity(binding);
  }

  @Override
  public void onDetachedFromActivity() {
    teardownActivity();
  }

  private void teardownActivity() {
    activityBinding = null;
    activity = null;
    authTabLauncher = null;
    if (pending != null) {
      finishPending(errorMap("cancelled", "Activity detached during WebAuth."));
    }
  }

  @Override
  public void onMethodCall(@NonNull MethodCall call, @NonNull Result result) {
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
      String chrome = findInstalledChromePackage();
      if (chrome != null) {
        authTabIntent.intent.setPackage(chrome);
        Log.i(TAG, "Launching AuthTabIntent via " + chrome);
      } else {
        Log.i(TAG, "Launching AuthTabIntent (default Custom Tabs provider)");
      }
      authTabIntent.launch(authTabLauncher, Uri.parse(url), scheme);
    } catch (Exception ex) {
      pending = null;
      result.success(
          errorMap(
              "authenticate_failed",
              ex.getLocalizedMessage() != null ? ex.getLocalizedMessage() : ex.toString()));
    }
  }

  @Nullable
  private String findInstalledChromePackage() {
    if (activity == null) {
      return null;
    }
    PackageManager pm = activity.getPackageManager();
    for (String pkg : CHROME_PACKAGES) {
      if (isPackageInstalled(pm, pkg)) {
        return pkg;
      }
    }
    return null;
  }

  private static boolean isPackageInstalled(PackageManager pm, String packageName) {
    try {
      pm.getPackageInfo(packageName, 0);
      return true;
    } catch (PackageManager.NameNotFoundException e) {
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
      finishPending(
          errorMap(
              "cancelled",
              "Authorization cancelled or Auth Tab unsupported (need Chrome 137+). "
                  + "Update Chrome and try again."));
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
