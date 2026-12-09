package dev.flet.flet;

import android.app.Activity;
import android.content.Intent;
import android.net.Uri;
import android.os.Bundle;

import androidx.annotation.Nullable;

/**
 * Receives custom-scheme OAuth redirects ({@code <scheme>://oauth_callback}) when
 * WebAuth falls back to an external browser (Auth Tab unavailable).
 *
 * <p>The activity and its intent-filter are declared by the app's own
 * manifest with the scheme resolved at build time (`flet build` renders it
 * into the app template), and the runtime {@code callback_scheme} must match
 * it. After handing the redirect over, the app is brought back to the
 * foreground so the user is not left looking at the browser tab — the
 * complete fallback described in Chrome's Auth Tab guide.
 */
public class WebAuthRedirectActivity extends Activity {

  @Override
  protected void onCreate(@Nullable Bundle savedInstanceState) {
    super.onCreate(savedInstanceState);
    handleIntent(getIntent());
    finish();
  }

  @Override
  protected void onNewIntent(Intent intent) {
    super.onNewIntent(intent);
    handleIntent(intent);
    finish();
  }

  /**
   * Hand the intent's redirect to the pending login, and return to the app
   * when it is that login's.
   */
  private void handleIntent(@Nullable Intent intent) {
    if (intent == null) {
      return;
    }
    Uri data = intent.getData();
    if (data != null && FletWebAuthPlugin.onRedirectUri(data)) {
      bringAppToFront();
    }
  }

  /** Return to the app (dismissing the browser tab from the foreground). */
  private void bringAppToFront() {
    Intent launchIntent = getPackageManager().getLaunchIntentForPackage(getPackageName());
    if (launchIntent != null) {
      launchIntent.addFlags(
          Intent.FLAG_ACTIVITY_NEW_TASK
              | Intent.FLAG_ACTIVITY_CLEAR_TOP
              | Intent.FLAG_ACTIVITY_SINGLE_TOP);
      startActivity(launchIntent);
    }
  }
}
