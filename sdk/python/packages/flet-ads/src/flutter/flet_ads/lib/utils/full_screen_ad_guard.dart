class FullScreenAdGuard {
  FullScreenAdGuard._();

  static bool _isShowing = false;

  static bool get isShowing => _isShowing;

  static bool tryClaim() {
    if (_isShowing) return false;
    _isShowing = true;
    return true;
  }

  static void release() {
    _isShowing = false;
  }
}
