/// Lets `flutter_timezone_plugin.dll` load on Windows versions without `icu.dll`.
///
/// The `flutter_timezone` plugin calls the ICU that ships with Windows to turn
/// the Windows time zone into an IANA one. Windows has shipped that ICU as one
/// `icu.dll` only since Windows 10 1903; Windows 10 1709 to 1809, Windows
/// Server 2019 and LTSC 2019 ship it as `icuuc.dll` and `icuin.dll`. A static
/// import of `icu.dll` would stop the app from starting there, so
/// `CMakeLists.txt` delay-loads it (`/DELAYLOAD:icu.dll`), and this file,
/// compiled into the plugin, handles a failed load:
///
/// - each ICU function is taken from `icuuc.dll` or `icuin.dll` instead;
/// - when neither has it, a stand-in reports `U_UNSUPPORTED_ERROR`. The plugin
///   then answers `Etc/Unknown` for the local time zone, which
///   `flet_notifications` replaces with UTC, and fails to list the available
///   time zones.
///
/// The plugin also imports `GetUserDefaultGeoName`, which Windows has only
/// since Windows 10 1709, so it still can't load on older versions.

#include <windows.h>

#include <delayimp.h>

// Windows' ICU uses `wchar_t` for UTF-16 code units, as the plugin does.
#define UCHAR_TYPE wchar_t
#include <icu.h>

#include <string.h>

#include <initializer_list>
#include <type_traits>

namespace {

/// Writes an empty ID and reports that no ICU is available.
int32_t U_EXPORT2 GetTimeZoneIDForWindowsIDUnavailable(const UChar* winid,
                                                      int32_t len,
                                                      const char* region,
                                                      UChar* id,
                                                      int32_t id_capacity,
                                                      UErrorCode* status) {
  if (id != nullptr && id_capacity > 0) {
    id[0] = 0;
  }
  if (status != nullptr) {
    *status = U_UNSUPPORTED_ERROR;
  }
  return 0;
}

/// Opens no enumeration and reports that no ICU is available.
UEnumeration* U_EXPORT2
OpenTimeZoneIDEnumerationUnavailable(USystemTimeZoneType zone_type,
                                     const char* region,
                                     const int32_t* raw_offset,
                                     UErrorCode* status) {
  if (status != nullptr) {
    *status = U_UNSUPPORTED_ERROR;
  }
  return nullptr;
}

/// Counts no elements, for the enumeration that was never opened.
int32_t U_EXPORT2 EnumCountUnavailable(UEnumeration* en, UErrorCode* status) {
  return 0;
}

/// Returns no element, for the enumeration that was never opened.
const char* U_EXPORT2 EnumNextUnavailable(UEnumeration* en,
                                          int32_t* result_length,
                                          UErrorCode* status) {
  if (result_length != nullptr) {
    *result_length = 0;
  }
  if (status != nullptr) {
    *status = U_UNSUPPORTED_ERROR;
  }
  return nullptr;
}

/// Closes nothing, for the enumeration that was never opened.
void U_EXPORT2 EnumCloseUnavailable(UEnumeration* en) {}

/// Names the error code that every stand-in reports.
const char* U_EXPORT2 ErrorNameUnavailable(UErrorCode code) {
  return "U_UNSUPPORTED_ERROR";
}

static_assert(std::is_same_v<decltype(&ucal_getTimeZoneIDForWindowsID),
                             decltype(&GetTimeZoneIDForWindowsIDUnavailable)>);
static_assert(std::is_same_v<decltype(&ucal_openTimeZoneIDEnumeration),
                             decltype(&OpenTimeZoneIDEnumerationUnavailable)>);
static_assert(std::is_same_v<decltype(&uenum_count),
                             decltype(&EnumCountUnavailable)>);
static_assert(
    std::is_same_v<decltype(&uenum_next), decltype(&EnumNextUnavailable)>);
static_assert(
    std::is_same_v<decltype(&uenum_close), decltype(&EnumCloseUnavailable)>);
static_assert(
    std::is_same_v<decltype(&u_errorName), decltype(&ErrorNameUnavailable)>);

/// An ICU function the plugin imports, and its stand-in.
struct IcuFunction {
  /// The function's exported name.
  const char* name;

  /// The stand-in used when no ICU library has the function.
  FARPROC unavailable;
};

/// The ICU functions `flutter_timezone_plugin.dll` imports.
const IcuFunction kIcuFunctions[] = {
    {"ucal_getTimeZoneIDForWindowsID",
     reinterpret_cast<FARPROC>(&GetTimeZoneIDForWindowsIDUnavailable)},
    {"ucal_openTimeZoneIDEnumeration",
     reinterpret_cast<FARPROC>(&OpenTimeZoneIDEnumerationUnavailable)},
    {"uenum_count", reinterpret_cast<FARPROC>(&EnumCountUnavailable)},
    {"uenum_next", reinterpret_cast<FARPROC>(&EnumNextUnavailable)},
    {"uenum_close", reinterpret_cast<FARPROC>(&EnumCloseUnavailable)},
    {"u_errorName", reinterpret_cast<FARPROC>(&ErrorNameUnavailable)},
};

/// Returns `name` from `icuuc.dll` or `icuin.dll` in `System32`, or its
/// stand-in when neither library has it.
FARPROC FindIcuFunction(const char* name) {
  static const HMODULE common =
      LoadLibraryExW(L"icuuc.dll", nullptr, LOAD_LIBRARY_SEARCH_SYSTEM32);
  static const HMODULE i18n =
      LoadLibraryExW(L"icuin.dll", nullptr, LOAD_LIBRARY_SEARCH_SYSTEM32);
  for (HMODULE library : {common, i18n}) {
    if (library != nullptr) {
      if (FARPROC proc = GetProcAddress(library, name)) {
        return proc;
      }
    }
  }
  for (const IcuFunction& function : kIcuFunctions) {
    if (strcmp(function.name, name) == 0) {
      return function.unavailable;
    }
  }
  return nullptr;
}

/// Handles a failed delay load of `icu.dll`.
///
/// When the library can't load, this plugin's own module stands in for it, so
/// that looking up each function there fails too and comes back here, where
/// `FindIcuFunction` supplies it. The stand-in handle holds its own reference
/// to the module, as a loaded library's would, because the delay-load helper
/// may free it. Failures for any other library are left to the default
/// handling.
FARPROC WINAPI DelayLoadFailureHook(unsigned notification,
                                    PDelayLoadInfo info) {
  if (_stricmp(info->szDll, "icu.dll") != 0) {
    return nullptr;
  }
  switch (notification) {
    case dliFailLoadLib: {
      HMODULE self = nullptr;
      GetModuleHandleExW(GET_MODULE_HANDLE_EX_FLAG_FROM_ADDRESS,
                         reinterpret_cast<LPCWSTR>(&DelayLoadFailureHook),
                         &self);
      return reinterpret_cast<FARPROC>(self);
    }
    case dliFailGetProc:
      if (info->dlp.fImportByName) {
        return FindIcuFunction(info->dlp.szProcName);
      }
      return nullptr;
    default:
      return nullptr;
  }
}

}  // namespace

/// The delay-load helper calls this hook when a delay-loaded library or
/// function can't be found.
extern "C" const PfnDliHook __pfnDliFailureHook2 = DelayLoadFailureHook;
