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
 * <p>AppAuth used {@code RedirectUriReceiverActivity} + {@code
 * appAuthRedirectScheme} for the same job. Manifest placeholder {@code
 * webAuthCallbackScheme} must match the runtime {@code callback_scheme}.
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

  private void handleIntent(@Nullable Intent intent) {
    if (intent == null) {
      return;
    }
    Uri data = intent.getData();
    if (data != null) {
      FletWebAuthPlugin.onRedirectUri(data);
    }
  }
}
