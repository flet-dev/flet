import 'package:flutter/widgets.dart';

import '../flet_backend.dart';
import '../models/control.dart';
import 'service_binding.dart';

class ServiceRegistry {
  final Control control;
  final String propertyName;
  final FletBackend backend;
  final Map<int, ServiceBinding> _services = {};

  ServiceRegistry(
      {required this.control,
      required this.propertyName,
      required this.backend}) {
    debugPrint("Init service registry: ${control.id}");
    control.addListener(_onServicesUpdated);
    _onServicesUpdated();
  }

  void _onServicesUpdated() {
    var serviceControls = control.children(propertyName);
    debugPrint("_onServicesUpdated(${serviceControls.length})");

    // Removed services, and services whose Control was replaced: after a
    // reconnect, or when the app restarts, a service can come back with the
    // same id in a new Control, which is the one that calls from Python reach.
    for (var MapEntry(key: serviceId, value: service)
        in _services.entries.toList()) {
      if (!serviceControls.any(
          (serviceControl) => identical(serviceControl, service.control))) {
        _services.remove(serviceId);
        // A service that fails to dispose must not keep the ones below from
        // being created.
        try {
          service.dispose();
        } catch (e) {
          debugPrint("Error disposing service $serviceId: $e");
        }
      }
    }

    // newly added services
    for (var serviceControl in serviceControls) {
      if (!_services.containsKey(serviceControl.id)) {
        // Isolate failures per service. ServiceBinding throws for a control
        // type no extension can build ("Unknown service"), and letting that
        // escape aborts this loop, so every service *after* the offending one
        // is silently never bound — later invokeMethod calls on them then hang
        // until they time out. Skip the bad entry and keep going instead.
        try {
          _services[serviceControl.id] =
              ServiceBinding(control: serviceControl, backend: backend);
        } catch (e) {
          debugPrint(
              "Error creating service ${serviceControl.type}(${serviceControl.id}): $e");
        }
      }
    }
  }

  void dispose() {
    control.removeListener(_onServicesUpdated);
    for (var service in _services.values) {
      service.dispose();
    }
    _services.clear();
  }
}
